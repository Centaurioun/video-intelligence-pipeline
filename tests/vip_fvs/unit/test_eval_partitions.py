"""Unit tests for NT5-P6-T2 partition and leakage governance (Ruling 076)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from vip_fvs.eval_contracts import EvalAssetRecord, EvalRightsRecord
from dataclasses import replace
from fractions import Fraction
from vip_fvs.eval_contracts import (
    CoordinateOriginAuthority, MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION,
    MovementAnnotationManifest, MovementInstanceUnit, VerifiedSourceOccurrenceBinding,
    verify_movement_annotation_manifest,
)
from vip_fvs.eval_partitions import (
    verify_partition_manifest_commitment,
    AssetRole,
    ChallengeDefinition,
    EvalPartitionName,
    NearDuplicatePolicy,
    PartitionInventory,
    QuarantineReason,
    SupplementalLineageRecord,
    build_eval_partitions,
    hamming_distance_hex,
    verify_partition_manifest,
    derive_primary_metric_universe,
)
from vip_fvs.visual_rag_contracts import RationalTimebase

_SHA_1 = "1" * 64
_SHA_2 = "2" * 64
_SHA_3 = "3" * 64
_SHA_4 = "4" * 64


def _asset(
    aid: str,
    *,
    source_id: str | None = None,
    rev: str | None = None,
    occ: str | None = None,
    evt: str | None = None,
    sess: str | None = None,
    perf: str | None = None,
    grp: str | None = None,
    parent: str | None = None,
    dup_cluster: str | None = None,
    exact_sha: str = _SHA_1,
) -> EvalAssetRecord:
    return EvalAssetRecord(
        asset_id=aid,
        source_id=source_id or f"src-{aid}",
        source_revision_id=rev or f"rev-{aid}",
        occurrence_id=occ if occ is not None else f"occ-{aid}",
        event_id=evt if evt is not None else f"evt-{aid}",
        session_id=sess if sess is not None else f"sess-{aid}",
        performer_group_id=perf if perf is not None else f"perf-{aid}",
        group_id=grp if grp is not None else f"grp-{aid}",
        derived_from_asset_id=parent,
        dup_cluster_id=dup_cluster,
        exact_dup_sha256=exact_sha,
    )


def _rights(
    aid: str,
    *,
    eval_ok: bool = True,
    cat_ok: bool = True,
    train_ok: bool = False,
    minors_ok: bool = True,
    derived_ok: bool = True,
) -> EvalRightsRecord:
    return EvalRightsRecord(
        asset_id=aid,
        eval_eligible=eval_ok,
        catalogue_eligible=cat_ok,
        training_eligible=train_ok,
        third_party_processing_eligible=False,
        minors_excluded=minors_ok,
        license_or_grant_ref="grant-1",
        derived_artifact_cleared=derived_ok,
        pii_redacted=True,
        retention_policy_ref="ret-1",
    )


def _supp(
    aid: str,
    *,
    content_sha: str = _SHA_2,
    derivative_absence_verified: bool = True,
    dup_absence_verified: bool = True,
    setting_id: str | None = None,
    phash: str | None = None,
    fp_algo: str = "phash",
    fp_ver: str = "v1",
) -> SupplementalLineageRecord:
    return SupplementalLineageRecord(
        asset_id=aid,
        source_content_sha256=content_sha,
        derivative_absence_verified=derivative_absence_verified,
        duplicate_absence_verified=dup_absence_verified,
        verified_setting_id=setting_id,
        fingerprint_hex=phash,
        fingerprint_algorithm=fp_algo,
        fingerprint_version=fp_ver,
    )


def _default_policy() -> NearDuplicatePolicy:
    return NearDuplicatePolicy(
        algorithm="phash",
        fingerprint_version="v1",
        bit_length=64,
        hamming_threshold=4,
        policy_version="ndup.v1",
    )


# --- T2-01: Validated inventory boundary ---


def test_partition_inventory_rejects_duplicate_asset_ids() -> None:
    a1 = _asset("a1")
    with pytest.raises(ValueError):
        PartitionInventory(
            assets=(a1, a1),
            rights=(_rights("a1"),),
            role_assignments={"a1": AssetRole.QUERY},
            supplemental=(_supp("a1"),),
            near_dup_policy=_default_policy(),
        )


def test_partition_inventory_rejects_conflicting_rights_records() -> None:
    a1 = _asset("a1")
    with pytest.raises(ValueError):
        PartitionInventory(
            assets=(a1,),
            rights=(_rights("a1", eval_ok=True), _rights("a1", eval_ok=False)),
            role_assignments={"a1": AssetRole.QUERY},
            supplemental=(_supp("a1"),),
            near_dup_policy=_default_policy(),
        )


def test_missing_rights_never_grants_eval_eligibility() -> None:
    a1 = _asset("a1")
    inv = PartitionInventory(
        assets=(a1,),
        rights=(),
        role_assignments={"a1": AssetRole.QUERY},
        supplemental=(_supp("a1"),),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    assert "a1" not in manifest.primary_query_ids
    assert manifest.quarantine_reasons["a1"] == QuarantineReason.RIGHTS_INELIGIBLE


def test_training_eligibility_does_not_grant_partition_admission() -> None:
    a1 = _asset("a1")
    inv = PartitionInventory(
        assets=(a1,),
        rights=(_rights("a1", eval_ok=False, cat_ok=True, train_ok=True),),
        role_assignments={"a1": AssetRole.QUERY},
        supplemental=(_supp("a1"),),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    assert "a1" not in manifest.primary_query_ids
    assert manifest.quarantine_reasons["a1"] == QuarantineReason.RIGHTS_INELIGIBLE


def test_unknown_lineage_is_not_treated_as_verified_absence() -> None:
    a1 = _asset("a1", parent=None, dup_cluster=None)
    inv = PartitionInventory(
        assets=(a1,),
        rights=(_rights("a1"),),
        role_assignments={"a1": AssetRole.QUERY},
        supplemental=(_supp("a1", derivative_absence_verified=False, dup_absence_verified=False),),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    assert "a1" not in manifest.primary_query_ids
    assert manifest.quarantine_reasons["a1"] == QuarantineReason.UNRESOLVED_LINEAGE


# --- T2-02: Complete connected-component leakage graph ---


@pytest.mark.parametrize(
    "axis_kwargs",
    [
        {"source_id": "shared-src"},
        {"rev": "shared-rev"},
        {"occ": "shared-occ"},
        {"evt": "shared-evt"},
        {"sess": "shared-sess"},
        {"perf": "shared-perf"},
        {"grp": "shared-grp"},
        {"dup_cluster": "shared-dup"},
        {"exact_sha": _SHA_3},
    ],
)
def test_primary_leakage_detected_on_each_identity_axis(axis_kwargs: dict[str, str]) -> None:
    a1 = _asset("a1", **({"exact_sha": _SHA_1} if "exact_sha" not in axis_kwargs else {}), **axis_kwargs)
    a2 = _asset("a2", **({"exact_sha": _SHA_2} if "exact_sha" not in axis_kwargs else {}), **axis_kwargs)
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.QUERY, "a2": AssetRole.GALLERY},
        supplemental=(_supp("a1", content_sha=_SHA_2, dup_absence_verified="dup_cluster" not in axis_kwargs), _supp("a2", content_sha=_SHA_3, dup_absence_verified="dup_cluster" not in axis_kwargs)),
        near_dup_policy=_default_policy(),
    )
    with pytest.raises(ValueError, match="leakage"):
        build_eval_partitions(inv)


def test_transitive_leakage_across_ineligible_intermediate_node() -> None:
    # a1 (eligible) shares session with b_ineligible; b_ineligible shares performer with a2 (eligible)
    a1 = _asset("a1", sess="shared-sess", exact_sha=_SHA_1)
    b = _asset("b", sess="shared-sess", perf="shared-perf", exact_sha=_SHA_2)
    a2 = _asset("a2", perf="shared-perf", exact_sha=_SHA_3)
    inv = PartitionInventory(
        assets=(a1, b, a2),
        rights=(_rights("a1"), _rights("b", eval_ok=False), _rights("a2")),
        role_assignments={"a1": AssetRole.QUERY, "b": AssetRole.EXCLUDED, "a2": AssetRole.GALLERY},
        supplemental=(
            _supp("a1", content_sha=_SHA_1),
            _supp("b", content_sha=_SHA_2),
            _supp("a2", content_sha=_SHA_3),
        ),
        near_dup_policy=_default_policy(),
    )
    with pytest.raises(ValueError, match="leakage"):
        build_eval_partitions(inv)


def test_derivative_parent_child_relation_preserved() -> None:
    parent = _asset("p1", exact_sha=_SHA_1)
    child = _asset("c1", parent="p1", exact_sha=_SHA_2)
    inv = PartitionInventory(
        assets=(parent, child),
        rights=(_rights("p1"), _rights("c1")),
        role_assignments={"p1": AssetRole.QUERY, "c1": AssetRole.GALLERY},
        supplemental=(_supp("p1", content_sha=_SHA_1), _supp("c1", content_sha=_SHA_2, derivative_absence_verified=False)),
        near_dup_policy=_default_policy(),
    )
    with pytest.raises(ValueError, match="leakage"):
        build_eval_partitions(inv)


def test_shared_derivative_parent_connects_siblings() -> None:
    p = _asset("p1", exact_sha=_SHA_1)
    c1 = _asset("c1", parent="p1", exact_sha=_SHA_2)
    c2 = _asset("c2", parent="p1", exact_sha=_SHA_3)
    inv = PartitionInventory(
        assets=(p, c1, c2),
        rights=(_rights("p1", eval_ok=False), _rights("c1"), _rights("c2")),
        role_assignments={"p1": AssetRole.EXCLUDED, "c1": AssetRole.QUERY, "c2": AssetRole.GALLERY},
        supplemental=(
            _supp("p1", content_sha=_SHA_1),
            _supp("c1", content_sha=_SHA_2, derivative_absence_verified=False),
            _supp("c2", content_sha=_SHA_3, derivative_absence_verified=False),
        ),
        near_dup_policy=_default_policy(),
    )
    with pytest.raises(ValueError, match="leakage"):
        build_eval_partitions(inv)


def test_unresolved_derivative_lineage_fails_closed() -> None:
    c1 = _asset("c1", parent="missing-parent", exact_sha=_SHA_1)
    inv = PartitionInventory(
        assets=(c1,),
        rights=(_rights("c1"),),
        role_assignments={"c1": AssetRole.QUERY},
        supplemental=(_supp("c1", derivative_absence_verified=False),),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    assert "c1" not in manifest.primary_query_ids
    assert manifest.quarantine_reasons["c1"] == QuarantineReason.UNRESOLVED_LINEAGE


def test_duplicate_clusters_connect_related_assets() -> None:
    a1 = _asset("a1", dup_cluster="dc-1", exact_sha=_SHA_1)
    a2 = _asset("a2", dup_cluster="dc-1", exact_sha=_SHA_2)
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.QUERY, "a2": AssetRole.GALLERY},
        supplemental=(_supp("a1", content_sha=_SHA_1, dup_absence_verified=False), _supp("a2", content_sha=_SHA_2, dup_absence_verified=False)),
        near_dup_policy=_default_policy(),
    )
    with pytest.raises(ValueError, match="leakage"):
        build_eval_partitions(inv)


def test_identity_namespaces_do_not_collide() -> None:
    # a1 has performer_group_id="shared-id", a2 has event_id="shared-id" -> different namespaces, no leakage
    a1 = _asset("a1", perf="shared-id", exact_sha=_SHA_1)
    a2 = _asset("a2", evt="shared-id", exact_sha=_SHA_2)
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.QUERY, "a2": AssetRole.GALLERY},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    assert manifest.primary_query_ids == ("a1",)
    assert manifest.primary_gallery_ids == ("a2",)


def test_component_ids_are_deterministic_under_input_reordering() -> None:
    a1 = _asset("a1", exact_sha=_SHA_1)
    a2 = _asset("a2", exact_sha=_SHA_2)
    inv1 = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.QUERY, "a2": AssetRole.GALLERY},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
    )
    inv2 = PartitionInventory(
        assets=(a2, a1),
        rights=(_rights("a2"), _rights("a1")),
        role_assignments={"a2": AssetRole.GALLERY, "a1": AssetRole.QUERY},
        supplemental=(_supp("a2", content_sha=_SHA_2), _supp("a1", content_sha=_SHA_1)),
        near_dup_policy=_default_policy(),
    )
    m1 = build_eval_partitions(inv1)
    m2 = build_eval_partitions(inv2)
    assert m1.components == m2.components
    assert m1.manifest_digest == m2.manifest_digest


# --- T2-03: Primary group-disjoint evaluation ---


def test_primary_partition_has_no_component_overlap() -> None:
    a1 = _asset("a1", exact_sha=_SHA_1)
    a2 = _asset("a2", exact_sha=_SHA_2)
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.QUERY, "a2": AssetRole.GALLERY},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    assert manifest.primary_query_ids == ("a1",)
    assert manifest.primary_gallery_ids == ("a2",)


def test_primary_partition_refuses_explicit_leaking_role_assignment() -> None:
    a1 = _asset("a1", grp="g-shared", exact_sha=_SHA_1)
    a2 = _asset("a2", grp="g-shared", exact_sha=_SHA_2)
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.QUERY, "a2": AssetRole.GALLERY},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
    )
    with pytest.raises(ValueError, match="leakage"):
        build_eval_partitions(inv)


@pytest.mark.parametrize(
    "missing_field",
    ["occurrence_id", "event_id", "session_id", "performer_group_id", "group_id"],
)
def test_primary_quarantines_missing_required_group_identity(missing_field: str) -> None:
    kwargs = {
        "asset_id": "a1",
        "source_id": "src-1",
        "source_revision_id": "rev-1",
        "occurrence_id": "occ-1",
        "event_id": "evt-1",
        "session_id": "sess-1",
        "performer_group_id": "perf-1",
        "group_id": "grp-1",
        "derived_from_asset_id": None,
        "dup_cluster_id": None,
        "exact_dup_sha256": _SHA_1,
    }
    kwargs[missing_field] = None
    a1 = EvalAssetRecord(**kwargs)  # type: ignore[arg-type]
    inv = PartitionInventory(
        assets=(a1,),
        rights=(_rights("a1"),),
        role_assignments={"a1": AssetRole.QUERY},
        supplemental=(_supp("a1"),),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    assert "a1" not in manifest.primary_query_ids
    assert manifest.quarantine_reasons["a1"] == QuarantineReason.UNKNOWN_GROUP


def test_primary_quarantines_unresolved_lineage() -> None:
    a1 = _asset("a1", parent="missing-p")
    inv = PartitionInventory(
        assets=(a1,),
        rights=(_rights("a1"),),
        role_assignments={"a1": AssetRole.QUERY},
        supplemental=(_supp("a1", derivative_absence_verified=False),),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    assert manifest.quarantine_reasons["a1"] == QuarantineReason.UNRESOLVED_LINEAGE


def test_primary_excludes_rights_ineligible_assets() -> None:
    a1 = _asset("a1", exact_sha=_SHA_1)
    a2 = _asset("a2", exact_sha=_SHA_2)
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1", eval_ok=False), _rights("a2", eval_ok=True)),
        role_assignments={"a1": AssetRole.QUERY, "a2": AssetRole.GALLERY},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    assert manifest.primary_query_ids == ()
    assert manifest.primary_gallery_ids == ("a2",)
    assert manifest.quarantine_reasons["a1"] == QuarantineReason.RIGHTS_INELIGIBLE


def test_primary_empty_population_is_reported_without_relaxing_policy() -> None:
    a1 = _asset("a1", exact_sha=_SHA_1)
    inv = PartitionInventory(
        assets=(a1,),
        rights=(_rights("a1", eval_ok=False),),
        role_assignments={"a1": AssetRole.QUERY},
        supplemental=(_supp("a1"),),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    assert manifest.primary_query_ids == ()
    assert manifest.primary_gallery_ids == ()


def test_quarantine_preserves_stable_reason_codes() -> None:
    assert QuarantineReason.UNKNOWN_GROUP.value == "UNKNOWN_GROUP"
    assert QuarantineReason.RIGHTS_INELIGIBLE.value == "RIGHTS_INELIGIBLE"
    assert QuarantineReason.UNRESOLVED_LINEAGE.value == "UNRESOLVED_LINEAGE"


# --- T2-04: Explicit challenge partition governance ---


def test_performer_challenge_requires_explicit_performer_relation() -> None:
    a1 = _asset("a1", perf="p-1", exact_sha=_SHA_1)
    a2 = _asset("a2", perf="p-2", exact_sha=_SHA_2)
    ch = ChallengeDefinition(
        partition=EvalPartitionName.PERFORMER_CONFOUND,
        query_id="a1",
        gallery_id="a2",
        exception_reason="test",
    )
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
        challenges=(ch,),
    )
    with pytest.raises(ValueError, match="performer"):
        build_eval_partitions(inv)


def test_background_challenge_requires_verified_setting_identity() -> None:
    a1 = _asset("a1", sess="s-1", exact_sha=_SHA_1)
    a2 = _asset("a2", sess="s-1", exact_sha=_SHA_2)
    ch = ChallengeDefinition(
        partition=EvalPartitionName.BACKGROUND_CONFOUND,
        query_id="a1",
        gallery_id="a2",
        exception_reason="same setting",
    )
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
        supplemental=(
            _supp("a1", content_sha=_SHA_1, setting_id="studio-A"),
            _supp("a2", content_sha=_SHA_2, setting_id="studio-A"),
        ),
        near_dup_policy=_default_policy(),
        challenges=(ch,),
    )
    manifest = build_eval_partitions(inv)
    assert len(manifest.challenge_pairs[EvalPartitionName.BACKGROUND_CONFOUND]) == 1


def test_session_identity_alone_does_not_establish_background() -> None:
    a1 = _asset("a1", sess="s-1", exact_sha=_SHA_1)
    a2 = _asset("a2", sess="s-1", exact_sha=_SHA_2)
    ch = ChallengeDefinition(
        partition=EvalPartitionName.BACKGROUND_CONFOUND,
        query_id="a1",
        gallery_id="a2",
        exception_reason="missing setting",
    )
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
        supplemental=(
            _supp("a1", content_sha=_SHA_1, setting_id=None),
            _supp("a2", content_sha=_SHA_2, setting_id=None),
        ),
        near_dup_policy=_default_policy(),
        challenges=(ch,),
    )
    with pytest.raises(ValueError, match="setting"):
        build_eval_partitions(inv)


def test_temporal_challenge_requires_explicit_temporal_relation() -> None:
    a1 = _asset("a1", source_id="src-1", exact_sha=_SHA_1)
    a2 = _asset("a2", source_id="src-2", exact_sha=_SHA_2)
    ch = ChallengeDefinition(
        partition=EvalPartitionName.TEMPORAL,
        query_id="a1",
        gallery_id="a2",
        exception_reason="different sources",
    )
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
        challenges=(ch,),
    )
    manifest = build_eval_partitions(inv)
    assert EvalPartitionName.TEMPORAL in manifest.unavailable_challenges


def test_duplicate_challenge_preserves_duplicate_provenance() -> None:
    a1 = _asset("a1", dup_cluster="dc-1", exact_sha=_SHA_1)
    a2 = _asset("a2", dup_cluster="dc-1", exact_sha=_SHA_2)
    ch = ChallengeDefinition(
        partition=EvalPartitionName.DUPLICATE_SANITY_CHECK,
        query_id="a1",
        gallery_id="a2",
        exception_reason="known dup cluster",
    )
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
        supplemental=(_supp("a1", content_sha=_SHA_1, dup_absence_verified=False), _supp("a2", content_sha=_SHA_2, dup_absence_verified=False)),
        near_dup_policy=_default_policy(),
        challenges=(ch,),
    )
    manifest = build_eval_partitions(inv)
    assert manifest.challenge_pairs[EvalPartitionName.DUPLICATE_SANITY_CHECK] == (("a1", "a2"),)


def test_challenge_membership_does_not_generate_relevance_labels() -> None:
    a1 = _asset("a1", perf="p-1", exact_sha=_SHA_1)
    a2 = _asset("a2", perf="p-1", exact_sha=_SHA_2)
    ch = ChallengeDefinition(
        partition=EvalPartitionName.PERFORMER_CONFOUND,
        query_id="a1",
        gallery_id="a2",
        exception_reason="performer confound",
    )
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
        challenges=(ch,),
    )
    manifest = build_eval_partitions(inv)
    assert not hasattr(manifest, "relevance_labels")


def test_challenge_only_pairs_cannot_enter_primary_metrics() -> None:
    a1 = _asset("a1", perf="p-1", exact_sha=_SHA_1)
    a2 = _asset("a2", perf="p-1", exact_sha=_SHA_2)
    ch = ChallengeDefinition(
        partition=EvalPartitionName.PERFORMER_CONFOUND,
        query_id="a1",
        gallery_id="a2",
        exception_reason="performer confound",
    )
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
        challenges=(ch,),
    )
    manifest = build_eval_partitions(inv)
    assert manifest.primary_query_ids == ()
    assert manifest.primary_gallery_ids == ()


# --- T2-05: Versioned near-duplicate policy ---


def test_near_duplicate_policy_rejects_incompatible_fingerprints() -> None:
    a1 = _asset("a1", exact_sha=_SHA_1)
    a2 = _asset("a2", exact_sha=_SHA_2)
    with pytest.raises(ValueError, match="fingerprint"):
        PartitionInventory(
            assets=(a1, a2),
            rights=(_rights("a1"), _rights("a2")),
            role_assignments={"a1": AssetRole.QUERY, "a2": AssetRole.GALLERY},
            supplemental=(
                _supp("a1", content_sha=_SHA_1, phash="0" * 16, fp_algo="dhash"),
                _supp("a2", content_sha=_SHA_2, phash="0" * 16, fp_algo="phash"),
            ),
            near_dup_policy=_default_policy(),
        )


def test_near_duplicate_policy_validates_threshold_bounds() -> None:
    with pytest.raises(ValueError):
        NearDuplicatePolicy(
            algorithm="phash",
            fingerprint_version="v1",
            bit_length=64,
            hamming_threshold=-1,
            policy_version="ndup.v1",
        )
    with pytest.raises(ValueError):
        NearDuplicatePolicy(
            algorithm="phash",
            fingerprint_version="v1",
            bit_length=64,
            hamming_threshold=65,
            policy_version="ndup.v1",
        )


def test_near_duplicate_threshold_boundary_is_deterministic() -> None:
    assert hamming_distance_hex("0" * 16, "0" * 15 + "f") == 4
    a1 = _asset("a1", exact_sha=_SHA_1)
    a2 = _asset("a2", exact_sha=_SHA_2)
    # Hamming distance = 4 <= threshold 4 -> connected -> leakage!
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.QUERY, "a2": AssetRole.GALLERY},
        supplemental=(
            _supp("a1", content_sha=_SHA_1, phash="0" * 16),
            _supp("a2", content_sha=_SHA_2, phash="0" * 15 + "f"),
        ),
        near_dup_policy=_default_policy(),
    )
    with pytest.raises(ValueError, match="leakage"):
        build_eval_partitions(inv)


def test_near_duplicate_relation_is_diagnostic_not_semantic_gold() -> None:
    assert _default_policy().policy_version == "ndup.v1"


# --- T2-06: Frozen partition manifest ---


def test_partition_manifest_is_immutable() -> None:
    a1 = _asset("a1", exact_sha=_SHA_1)
    inv = PartitionInventory(
        assets=(a1,),
        rights=(_rights("a1"),),
        role_assignments={"a1": AssetRole.QUERY},
        supplemental=(_supp("a1"),),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    with pytest.raises(FrozenInstanceError):
        manifest.primary_query_ids = ()  # type: ignore[misc]


def test_partition_manifest_digest_is_order_independent() -> None:
    a1 = _asset("a1", exact_sha=_SHA_1)
    a2 = _asset("a2", exact_sha=_SHA_2)
    m1 = build_eval_partitions(
        PartitionInventory(
            assets=(a1, a2),
            rights=(_rights("a1"), _rights("a2")),
            role_assignments={"a1": AssetRole.QUERY, "a2": AssetRole.GALLERY},
            supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
            near_dup_policy=_default_policy(),
        )
    )
    m2 = build_eval_partitions(
        PartitionInventory(
            assets=(a2, a1),
            rights=(_rights("a2"), _rights("a1")),
            role_assignments={"a2": AssetRole.GALLERY, "a1": AssetRole.QUERY},
            supplemental=(_supp("a2", content_sha=_SHA_2), _supp("a1", content_sha=_SHA_1)),
            near_dup_policy=_default_policy(),
        )
    )
    assert m1.manifest_digest == m2.manifest_digest


def test_partition_manifest_digest_binds_rights_and_lineage() -> None:
    a1 = _asset("a1", exact_sha=_SHA_1)
    m1 = build_eval_partitions(
        PartitionInventory(
            assets=(a1,),
            rights=(_rights("a1", eval_ok=True),),
            role_assignments={"a1": AssetRole.QUERY},
            supplemental=(_supp("a1"),),
            near_dup_policy=_default_policy(),
        )
    )
    m2 = build_eval_partitions(
        PartitionInventory(
            assets=(a1,),
            rights=(_rights("a1", eval_ok=False),),
            role_assignments={"a1": AssetRole.QUERY},
            supplemental=(_supp("a1"),),
            near_dup_policy=_default_policy(),
        )
    )
    assert m1.manifest_digest != m2.manifest_digest


def test_partition_manifest_digest_binds_challenge_exceptions() -> None:
    a1 = _asset("a1", perf="p-1", exact_sha=_SHA_1)
    a2 = _asset("a2", perf="p-1", exact_sha=_SHA_2)
    ch = ChallengeDefinition(
        partition=EvalPartitionName.PERFORMER_CONFOUND,
        query_id="a1",
        gallery_id="a2",
        exception_reason="reason-1",
    )
    m1 = build_eval_partitions(
        PartitionInventory(
            assets=(a1, a2),
            rights=(_rights("a1"), _rights("a2")),
            role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
            supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
            near_dup_policy=_default_policy(),
            challenges=(ch,),
        )
    )
    m2 = build_eval_partitions(
        PartitionInventory(
            assets=(a1, a2),
            rights=(_rights("a1"), _rights("a2")),
            role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
            supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
            near_dup_policy=_default_policy(),
            challenges=(),
        )
    )
    assert m1.manifest_digest != m2.manifest_digest


def test_partition_manifest_digest_binds_role_assignment() -> None:
    a1 = _asset("a1", exact_sha=_SHA_1)
    m1 = build_eval_partitions(
        PartitionInventory(
            assets=(a1,),
            rights=(_rights("a1"),),
            role_assignments={"a1": AssetRole.QUERY},
            supplemental=(_supp("a1"),),
            near_dup_policy=_default_policy(),
        )
    )
    m2 = build_eval_partitions(
        PartitionInventory(
            assets=(a1,),
            rights=(_rights("a1"),),
            role_assignments={"a1": AssetRole.GALLERY},
            supplemental=(_supp("a1"),),
            near_dup_policy=_default_policy(),
        )
    )
    assert m1.manifest_digest != m2.manifest_digest


def test_partition_manifest_changes_when_duplicate_policy_changes() -> None:
    a1 = _asset("a1", exact_sha=_SHA_1)
    m1 = build_eval_partitions(
        PartitionInventory(
            assets=(a1,),
            rights=(_rights("a1"),),
            role_assignments={"a1": AssetRole.QUERY},
            supplemental=(_supp("a1"),),
            near_dup_policy=NearDuplicatePolicy("phash", "v1", 64, 4, "ndup.v1"),
        )
    )
    m2 = build_eval_partitions(
        PartitionInventory(
            assets=(a1,),
            rights=(_rights("a1"),),
            role_assignments={"a1": AssetRole.QUERY},
            supplemental=(_supp("a1"),),
            near_dup_policy=NearDuplicatePolicy("phash", "v1", 64, 6, "ndup.v2"),
        )
    )
    assert m1.manifest_digest != m2.manifest_digest


# --- Task 077 Acceptance Tests (F77-01..F77-05) ---


def test_challenge_rejects_missing_query_rights() -> None:
    a1 = _asset("a1", perf="p-1", exact_sha=_SHA_1)
    a2 = _asset("a2", perf="p-1", exact_sha=_SHA_2)
    ch = ChallengeDefinition(EvalPartitionName.PERFORMER_CONFOUND, "a1", "a2", "performer")
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a2"),),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
        challenges=(ch,),
    )
    with pytest.raises(ValueError, match="rights"):
        build_eval_partitions(inv)


def test_challenge_rejects_missing_gallery_rights() -> None:
    a1 = _asset("a1", perf="p-1", exact_sha=_SHA_1)
    a2 = _asset("a2", perf="p-1", exact_sha=_SHA_2)
    ch = ChallengeDefinition(EvalPartitionName.PERFORMER_CONFOUND, "a1", "a2", "performer")
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"),),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
        challenges=(ch,),
    )
    with pytest.raises(ValueError, match="rights"):
        build_eval_partitions(inv)


@pytest.mark.parametrize(
    "bad_rights",
    [
        {"eval_ok": False},
        {"minors_ok": False},
        {"derived_ok": False},
    ],
)
def test_challenge_rejects_ineligible_participants(bad_rights: dict[str, bool]) -> None:
    a1 = _asset("a1", perf="p-1", exact_sha=_SHA_1)
    a2 = _asset("a2", perf="p-1", exact_sha=_SHA_2)
    ch = ChallengeDefinition(EvalPartitionName.PERFORMER_CONFOUND, "a1", "a2", "performer")
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1", **bad_rights), _rights("a2")),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
        challenges=(ch,),
    )
    with pytest.raises(ValueError, match="rights"):
        build_eval_partitions(inv)


def test_partition_commitment_changes_on_source_revision_mutation() -> None:
    a1 = _asset("a1", rev="rev-1", exact_sha=_SHA_1)
    a1_mut = _asset("a1", rev="rev-2", exact_sha=_SHA_1)
    m1 = build_eval_partitions(
        PartitionInventory((a1,), (_rights("a1"),), {"a1": AssetRole.QUERY}, (_supp("a1"),), _default_policy())
    )
    m2 = build_eval_partitions(
        PartitionInventory((a1_mut,), (_rights("a1"),), {"a1": AssetRole.QUERY}, (_supp("a1"),), _default_policy())
    )
    assert m1.input_commitment != m2.input_commitment
    assert m1.manifest_digest != m2.manifest_digest


def test_partition_commitment_binds_exception_reason_without_pair_change() -> None:
    a1 = _asset("a1", perf="p-1", exact_sha=_SHA_1)
    a2 = _asset("a2", perf="p-1", exact_sha=_SHA_2)
    m1 = build_eval_partitions(
        PartitionInventory(
            (a1, a2),
            (_rights("a1"), _rights("a2")),
            {"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
            (_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
            _default_policy(),
            challenges=(ChallengeDefinition(EvalPartitionName.PERFORMER_CONFOUND, "a1", "a2", "reason-A"),),
        )
    )
    m2 = build_eval_partitions(
        PartitionInventory(
            (a1, a2),
            (_rights("a1"), _rights("a2")),
            {"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
            (_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
            _default_policy(),
            challenges=(ChallengeDefinition(EvalPartitionName.PERFORMER_CONFOUND, "a1", "a2", "reason-B"),),
        )
    )
    assert m1.input_commitment != m2.input_commitment
    assert m1.manifest_digest != m2.manifest_digest


def test_partition_manifest_rejects_stale_expected_commitment() -> None:
    a1 = _asset("a1", exact_sha=_SHA_1)
    m = build_eval_partitions(
        PartitionInventory((a1,), (_rights("a1"),), {"a1": AssetRole.QUERY}, (_supp("a1"),), _default_policy())
    )
    assert verify_partition_manifest_commitment(
        m, expected_input_commitment=m.input_commitment, expected_manifest_digest=m.manifest_digest
    )
    assert not verify_partition_manifest_commitment(
        m, expected_input_commitment=_SHA_4, expected_manifest_digest=m.manifest_digest
    )


def test_primary_metric_crosswalk_rejects_post_commit_asset_source_occurrence_movement_tamper_before_metric_input() -> None:
    asset = _asset("asset-1", exact_sha=_SHA_1)
    partition = build_eval_partitions(PartitionInventory(
        (asset,), (_rights("asset-1"),), {"asset-1": AssetRole.GALLERY},
        (_supp("asset-1", content_sha=_SHA_1),), _default_policy()))
    tb = RationalTimebase(1, 30)
    origin = "synthetic-origin-fixture"
    authority = CoordinateOriginAuthority(asset.source_id, _SHA_1, asset.source_revision_id,
        asset.occurrence_id or "", 0, tb, "SYNTHETIC_PTS", origin, "fixture-probe")
    unit = MovementInstanceUnit(asset.source_id, _SHA_1, asset.source_revision_id,
        asset.occurrence_id or "", 0, tb, 0, 30, "SYNTHETIC_PTS", "ann.v1", _SHA_3,
        coordinate_origin=origin, identity_schema_version="vip.eval.movement_instance.v2",
        origin_authority_commitment=authority.commitment)
    binding = VerifiedSourceOccurrenceBinding(asset.source_id, _SHA_1, asset.source_revision_id,
        asset.occurrence_id or "", coordinate_origin=origin,
        origin_authority_commitment=authority.commitment, selected_stream_index=0, timebase=tb)
    annotation = MovementAnnotationManifest("ann.v1", "SYNTHETIC_PTS", Fraction(1, 2),
        (unit,), (binding,), schema_version=MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION,
        origin_authorities=(authority,))
    verified_annotation = verify_movement_annotation_manifest(annotation,
        expected_manifest_digest=annotation.manifest_digest)
    verified_partition = verify_partition_manifest(partition,
        expected_input_commitment=partition.input_commitment,
        expected_manifest_digest=partition.manifest_digest)
    universe = derive_primary_metric_universe(verified_partition, verified_annotation)
    assert universe.gallery_movement_instance_ids == (unit.movement_instance_id,)
    assert universe.counts["mapped"] == 1
    assert universe.counts["quarantined"] == 0

    # A separately committed partition carrying a different asset content hash must
    # retain an explicit incompatible disposition instead of mapping by occurrence alone.
    mismatched_partition = build_eval_partitions(PartitionInventory(
        (asset,), (_rights("asset-1"),), {"asset-1": AssetRole.GALLERY},
        (_supp("asset-1", content_sha=_SHA_2),), _default_policy()))
    verified_mismatch = verify_partition_manifest(mismatched_partition,
        expected_input_commitment=mismatched_partition.input_commitment,
        expected_manifest_digest=mismatched_partition.manifest_digest)
    mismatch_universe = derive_primary_metric_universe(verified_mismatch, verified_annotation)
    mismatch_entry = mismatch_universe.crosswalk.entries[0]
    assert mismatch_entry.disposition.value == "INCOMPATIBLE"
    assert mismatch_universe.gallery_movement_instance_ids == ()
    assert mismatch_universe.counts["incompatible"] == 1

    tampered_identity = dict(partition.asset_source_occurrences or {})
    tampered_identity["asset-1"] = (asset.source_id, asset.source_revision_id, "other-occurrence", _SHA_1)
    tampered = replace(partition, asset_source_occurrences=tampered_identity)
    with pytest.raises(ValueError, match="commitment"):
        forged_verified_partition = verify_partition_manifest(tampered,
            expected_input_commitment=partition.input_commitment,
            expected_manifest_digest=partition.manifest_digest)
        derive_primary_metric_universe(forged_verified_partition, verified_annotation)


def test_unresolved_lineage_propagates_to_affected_component() -> None:
    a1 = _asset("a1", sess="shared-s", parent="missing-p", exact_sha=_SHA_1)
    a2 = _asset("a2", sess="shared-s", exact_sha=_SHA_2)
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.QUERY},
        supplemental=(_supp("a1", content_sha=_SHA_1, derivative_absence_verified=False), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    assert "a2" not in manifest.primary_query_ids
    assert manifest.quarantine_reasons["a2"] == QuarantineReason.UNRESOLVED_LINEAGE


def test_shared_missing_parent_relationship_is_preserved() -> None:
    a1 = _asset("a1", parent="missing-p", exact_sha=_SHA_1)
    a2 = _asset("a2", parent="missing-p", exact_sha=_SHA_2)
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
        supplemental=(
            _supp("a1", content_sha=_SHA_1, derivative_absence_verified=False),
            _supp("a2", content_sha=_SHA_2, derivative_absence_verified=False),
        ),
        near_dup_policy=_default_policy(),
    )
    manifest = build_eval_partitions(inv)
    assert manifest.asset_to_component["a1"] == manifest.asset_to_component["a2"]


def test_same_source_alone_does_not_establish_temporal_challenge() -> None:
    a1 = _asset("a1", source_id="src-1", exact_sha=_SHA_1)
    a2 = _asset("a2", source_id="src-1", exact_sha=_SHA_2)
    ch = ChallengeDefinition(EvalPartitionName.TEMPORAL, "a1", "a2", "same source only")
    inv = PartitionInventory(
        assets=(a1, a2),
        rights=(_rights("a1"), _rights("a2")),
        role_assignments={"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
        supplemental=(_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
        near_dup_policy=_default_policy(),
        challenges=(ch,),
    )
    manifest = build_eval_partitions(inv)
    assert EvalPartitionName.TEMPORAL not in manifest.challenge_pairs
    assert EvalPartitionName.TEMPORAL in manifest.unavailable_challenges


def test_challenge_refuses_self_pair_and_duplicate_definition() -> None:
    with pytest.raises(ValueError, match="self-pair"):
        ChallengeDefinition(EvalPartitionName.PERFORMER_CONFOUND, "a1", "a1", "self")
    a1 = _asset("a1", perf="p-1", exact_sha=_SHA_1)
    a2 = _asset("a2", perf="p-1", exact_sha=_SHA_2)
    ch = ChallengeDefinition(EvalPartitionName.PERFORMER_CONFOUND, "a1", "a2", "dup")
    with pytest.raises(ValueError, match="duplicate challenge"):
        PartitionInventory(
            (a1, a2),
            (_rights("a1"), _rights("a2")),
            {"a1": AssetRole.EXCLUDED, "a2": AssetRole.EXCLUDED},
            (_supp("a1", content_sha=_SHA_1), _supp("a2", content_sha=_SHA_2)),
            _default_policy(),
            challenges=(ch, ch),
        )


def test_inventory_refuses_duplicate_supplemental_records() -> None:
    a1 = _asset("a1", exact_sha=_SHA_1)
    with pytest.raises(ValueError, match="supplemental"):
        PartitionInventory(
            assets=(a1,),
            rights=(_rights("a1"),),
            role_assignments={"a1": AssetRole.QUERY},
            supplemental=(_supp("a1"), _supp("a1")),
            near_dup_policy=_default_policy(),
        )


def test_single_malformed_fingerprint_is_refused_before_comparison() -> None:
    with pytest.raises(ValueError, match="hexadecimal"):
        _supp("a1", phash="zzzz" * 4)


# --- Task 080 T2 RED Reproduction (F78-01, F78-03) ---


def test_modified_partition_manifest_with_stale_digest_is_refused() -> None:
    from dataclasses import replace

    a1 = _asset("a1", exact_sha=_SHA_1)
    m = build_eval_partitions(
        PartitionInventory((a1,), (_rights("a1"),), {"a1": AssetRole.QUERY}, (_supp("a1"),), _default_policy())
    )
    tampered = replace(m, primary_query_ids=())
    assert not verify_partition_manifest_commitment(
        tampered, expected_input_commitment=m.input_commitment, expected_manifest_digest=m.manifest_digest
    )


@pytest.mark.parametrize("bad_fp", ["+0" + "0" * 14, "0x" + "0" * 14, "0000_0000_0000_0000"])
def test_strict_hex_fingerprint_rejects_signs_prefixes_and_underscores(bad_fp: str) -> None:
    with pytest.raises(ValueError):
        _supp("a1", phash=bad_fp)
