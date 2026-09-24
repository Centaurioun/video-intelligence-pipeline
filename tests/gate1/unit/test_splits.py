import pytest

from gate1.errors import Gate1Error
from gate1.splits import (
    FrozenSplit,
    SourceRecord,
    SourceRelation,
    RelationDeclaration,
    validate_frozen_split_unchanged,
    validate_split,
)
from gate1.types import ByteIdentity, LeakageGroupId, SourceOccurrenceId, SourceRevisionId


def occurrence(value):
    return SourceOccurrenceId(value)


def revision(value):
    return SourceRevisionId(value)


def record(oid, split, *, rev="r1", byte=None, groups=(), custody="UNKNOWN", canonicality="UNKNOWN"):
    return SourceRecord(
        occurrence(oid), revision(rev), byte, tuple(LeakageGroupId(x) for x in groups),
        split, custody, canonicality,
    )


def split(*records):
    return FrozenSplit(tuple(records))


def test_same_exact_byte_triple_cross_split_is_rejected():
    identity = ByteIdentity("SHA-256", "a" * 64, 42)
    with pytest.raises(Gate1Error, match="SOURCE_SPLIT_LEAKAGE"):
        validate_split(split(record("a", "DEVELOPMENT", byte=identity), record("b", "EVALUATION", byte=identity)), ())


def test_same_revision_and_occurrence_are_distinct_from_byte_identity():
    a, b = record("a", "DEVELOPMENT", rev="shared-revision"), record("b", "EVALUATION", rev="shared-revision")
    validate_split(split(a, b), ())
    with pytest.raises(Gate1Error, match="INVALID_SPLIT_MEMBERSHIP"):
        validate_split(split(a, record("a", "EVALUATION")), ())


def test_declared_leakage_group_crossing_split_is_rejected():
    with pytest.raises(Gate1Error, match="SOURCE_SPLIT_LEAKAGE"):
        validate_split(split(record("a", "DEVELOPMENT", groups=["g"]), record("b", "EVALUATION", groups=["g"])), ())


def test_matched_without_preregistered_edge_does_not_merge_sources():
    relation = SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "MATCHED", .9, "dual-review", None)
    validate_split(split(record("a", "DEVELOPMENT"), record("b", "EVALUATION")), (relation,))


def test_matched_edge_requires_preregistered_class_evidence_threshold_and_review_rule():
    relation = SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "MATCHED", .9, "dual-review", RelationDeclaration("MATCHED", "MEASURED", .9, "dual-review"))
    with pytest.raises(Gate1Error, match="INVALID_SOURCE_RELATION"):
        validate_split(split(record("a", "DEVELOPMENT"), record("b", "EVALUATION")), (relation,))


def test_byte_identity_does_not_establish_custody_or_canonicality():
    identity = ByteIdentity("SHA-256", "b" * 64, 5)
    a, b = record("a", "DEVELOPMENT", byte=identity), record("b", "EVALUATION", byte=identity)
    assert a.custody == b.custody == "UNKNOWN"
    assert a.canonicality == b.canonicality == "UNKNOWN"
    with pytest.raises(Gate1Error, match="SOURCE_SPLIT_LEAKAGE"):
        validate_split(split(a, b), ())


def test_matched_never_implies_source_identity_canonicality_deletion_demotion_exclusion_or_scheduler_skip():
    relation = SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "MATCHED", .9, "dual-review", None)
    validate_split(split(record("a", "DEVELOPMENT"), record("b", "EVALUATION")), (relation,))


def test_new_qualifying_edge_after_freeze_invalidates_split_without_reallocation():
    initial = ()
    digest = SourceRelation.relations_digest(initial)
    changed = (SourceRelation(occurrence("a"), occurrence("b"), "EXACT_BYTES", "MEASURED", None, None, None),)
    with pytest.raises(Gate1Error, match="FROZEN_SPLIT_CHANGED"):
        validate_frozen_split_unchanged(digest, changed)


def test_unknown_identity_evidence_fails_closed():
    relation = SourceRelation(occurrence("a"), occurrence("b"), "EXACT_BYTES", "NOT_OBSERVED", None, None, None)
    with pytest.raises(Gate1Error, match="UNKNOWN_SOURCE_EVIDENCE"):
        validate_split(split(record("a", "DEVELOPMENT"), record("b", "EVALUATION")), (relation,))


def test_contradictory_identity_evidence_fails_closed():
    relations = (
        SourceRelation(occurrence("a"), occurrence("b"), "EXACT_BYTES", "MEASURED", None, None, None),
        SourceRelation(occurrence("a"), occurrence("b"), "DISJOINT", "MEASURED", None, None, None),
    )
    with pytest.raises(Gate1Error, match="CONTRADICTORY_SOURCE_EVIDENCE"):
        validate_split(split(record("a", "DEVELOPMENT"), record("b", "EVALUATION")), relations)


def test_split_membership_is_complete_unique_and_all_refs_resolve():
    with pytest.raises(Gate1Error, match="INVALID_SPLIT_MEMBERSHIP"):
        validate_split(split(record("a", "DEVELOPMENT"), record("a", "EVALUATION")), ())
    dangling = SourceRelation(occurrence("a"), occurrence("missing"), "EXACT_BYTES", "MEASURED", None, None, None)
    with pytest.raises(Gate1Error, match="INVALID_SOURCE_RELATION"):
        validate_split(split(record("a", "DEVELOPMENT"), record("b", "EVALUATION")), (dangling,))


def test_any_frozen_relation_mutation_invalidates_without_reallocation():
    prior = (SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "MATCHED", .8, "review", None),)
    digest = SourceRelation.relations_digest(prior)
    removed = ()
    reclassified = (SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "AUDIO_OBSERVED", .8, "review", None),)
    for current in (removed, reclassified):
        with pytest.raises(Gate1Error, match="FROZEN_SPLIT_CHANGED"):
            validate_frozen_split_unchanged(digest, current)
