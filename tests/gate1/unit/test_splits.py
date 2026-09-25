import json
from pathlib import Path

import pytest

import gate1.splits as splits_module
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
    with pytest.raises(Gate1Error, match="SOURCE_SPLIT_OVERLAP"):
        validate_split(split(record("a", "DEVELOPMENT", byte=identity), record("b", "EVALUATION", byte=identity)), ())


def test_same_revision_and_occurrence_are_distinct_from_byte_identity():
    # Identical revision IDs across two DIFFERENT occurrence IDs imply nothing about bytes.
    a, b = record("a", "DEVELOPMENT", rev="shared-revision"), record("b", "EVALUATION", rev="shared-revision")
    validate_split(split(a, b), ())
    with pytest.raises(Gate1Error, match="INVALID_SPLIT_MEMBERSHIP"):
        validate_split(split(a, record("a", "EVALUATION")), ())
    # Exact-byte detection is the (algorithm, digest, byte_count) triple: a differing byte
    # count is NOT an equal-byte link even when the digest matches.
    same_digest_different_size = (
        record("a", "DEVELOPMENT", rev="r1", byte=ByteIdentity("SHA-256", "c" * 64, 10)),
        record("b", "EVALUATION", rev="r2", byte=ByteIdentity("SHA-256", "c" * 64, 11)),
    )
    validate_split(split(*same_digest_different_size), ())
    # A differing revision ID with equal bytes must still be a detected link.
    with pytest.raises(Gate1Error, match="SOURCE_SPLIT_OVERLAP"):
        validate_split(split(
            record("a", "DEVELOPMENT", rev="r1", byte=ByteIdentity("SHA-256", "d" * 64, 7)),
            record("b", "EVALUATION", rev="r2", byte=ByteIdentity("SHA-256", "d" * 64, 7)),
        ), ())


def test_matched_without_preregistered_edge_does_not_merge_sources():
    relation = SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "MATCHED", .9, "dual-review", None)
    frozen = split(record("a", "DEVELOPMENT"), record("b", "EVALUATION"))
    membership_before = frozen.source_ids
    records_before = frozen.records
    validate_split(frozen, (relation,))
    # A bare MATCHED relation neither merges nor reallocates any source record.
    assert frozen.source_ids == membership_before
    assert frozen.records == records_before
    assert frozen.source_ids == {occurrence("a"), occurrence("b")}


def test_declared_leakage_group_crossing_split_is_rejected():
    with pytest.raises(Gate1Error, match="SOURCE_SPLIT_OVERLAP"):
        validate_split(split(record("a", "DEVELOPMENT", groups=["g"]), record("b", "EVALUATION", groups=["g"])), ())


def test_unpreregistered_matched_relation_is_accepted_without_merging():
    """A bare MATCHED relation is not an edge; the assertion-bearing body lives in
    test_matched_without_preregistered_edge_does_not_merge_sources above, which this
    name previously shadowed (17 test defs, 16 collected)."""
    relation = SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "MATCHED", .9, "dual-review", None)
    frozen = split(record("a", "DEVELOPMENT"), record("b", "EVALUATION"))
    validate_split(frozen, (relation,))
    assert frozen.source_ids == {occurrence("a"), occurrence("b")}


def test_matched_edge_requires_preregistered_class_evidence_threshold_and_review_rule():
    relation = SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "MATCHED", .9, "dual-review", RelationDeclaration("MATCHED", "MEASURED", .9, "dual-review"))
    with pytest.raises(Gate1Error, match="INVALID_SOURCE_RELATION"):
        validate_split(split(record("a", "DEVELOPMENT"), record("b", "EVALUATION")), (relation,))


def test_byte_identity_does_not_establish_custody_or_canonicality():
    identity = ByteIdentity("SHA-256", "b" * 64, 5)
    a, b = record("a", "DEVELOPMENT", byte=identity), record("b", "EVALUATION", byte=identity)
    assert a.custody == b.custody == "UNKNOWN"
    assert a.canonicality == b.canonicality == "UNKNOWN"
    with pytest.raises(Gate1Error, match="SOURCE_SPLIT_OVERLAP"):
        validate_split(split(a, b), ())


def test_matched_never_implies_source_identity_canonicality_deletion_demotion_exclusion_or_scheduler_skip():
    frozen = split(record("a", "DEVELOPMENT"), record("b", "EVALUATION"))
    membership_before = frozen.source_ids
    # A declaration that disagrees with its own relation is invalid preregistration.
    mismatched = SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "MATCHED", .9, "dual-review",
                                RelationDeclaration("MATCHED", "MEASURED", .9, "dual-review"))
    with pytest.raises(Gate1Error, match="INVALID_SOURCE_RELATION"):
        validate_split(frozen, (mismatched,))
    # A correctly declared MATCHED edge becomes a leakage constraint and is rejected across the
    # boundary; it still never authorizes exclusion, deletion, demotion, or reallocation.
    declared = SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "MATCHED", .9, "dual-review",
                              RelationDeclaration("MATCHED", "MATCHED", .9, "dual-review"))
    with pytest.raises(Gate1Error, match="SOURCE_SPLIT_OVERLAP"):
        validate_split(frozen, (declared,))
    assert frozen.source_ids == membership_before == {occurrence("a"), occurrence("b")}
    assert {record_.custody for record_ in frozen.records} == {"UNKNOWN"}
    assert {record_.canonicality for record_ in frozen.records} == {"UNKNOWN"}


def test_new_qualifying_edge_after_freeze_invalidates_split_without_reallocation():
    frozen = split(record("a", "DEVELOPMENT"), record("b", "EVALUATION"))
    membership_before = frozen.source_ids
    digest = splits_module.frozen_split_digest(frozen, ())
    # A newly discovered exact-byte link across the boundary invalidates the frozen version.
    changed = (SourceRelation(occurrence("a"), occurrence("b"), "EXACT_BYTES", "MEASURED", None, None, None),)
    with pytest.raises(Gate1Error, match="FROZEN_SPLIT_CHANGED"):
        validate_frozen_split_unchanged(digest, changed, frozen)
    # Invalidation reports a state change; it never reallocates, deletes, or demotes a source.
    assert frozen.source_ids == membership_before


def test_exact_bytes_relation_requires_identical_byte_evidence():
    # Both endpoints sit inside DEVELOPMENT, so this is not a cross-boundary leakage question:
    # unsupported byte evidence must simply never be honored as an exact-byte link.
    relation = SourceRelation(occurrence("a"), occurrence("b"), "EXACT_BYTES", "MEASURED", None, None, None)
    with pytest.raises(Gate1Error, match="CONTRADICTORY_SOURCE_EVIDENCE"):
        validate_split(split(record("a", "DEVELOPMENT"), record("b", "DEVELOPMENT"), record("c", "EVALUATION")), (relation,))
    differing = split(
        record("a", "DEVELOPMENT", byte=ByteIdentity("SHA-256", "e" * 64, 3)),
        record("b", "DEVELOPMENT", byte=ByteIdentity("SHA-256", "f" * 64, 3)),
        record("c", "EVALUATION"),
    )
    with pytest.raises(Gate1Error, match="CONTRADICTORY_SOURCE_EVIDENCE"):
        validate_split(differing, (relation,))
    agreeing = split(
        record("a", "DEVELOPMENT", byte=ByteIdentity("SHA-256", "e" * 64, 3)),
        record("b", "DEVELOPMENT", byte=ByteIdentity("SHA-256", "e" * 64, 3)),
        record("c", "EVALUATION"),
    )
    validate_split(agreeing, (relation,))


def test_freeze_binds_membership_and_record_level_qualifying_edges():
    original = split(
        record("a", "DEVELOPMENT", byte=ByteIdentity("SHA-256", "1" * 64, 4)),
        record("b", "EVALUATION", byte=ByteIdentity("SHA-256", "2" * 64, 4)),
    )
    digest = splits_module.frozen_split_digest(original, ())
    # Identical relations, different membership: a reallocated source invalidates the version.
    reallocated = split(
        record("a", "EVALUATION", byte=ByteIdentity("SHA-256", "1" * 64, 4)),
        record("b", "EVALUATION", byte=ByteIdentity("SHA-256", "2" * 64, 4)),
    )
    with pytest.raises(Gate1Error, match="FROZEN_SPLIT_CHANGED"):
        validate_frozen_split_unchanged(digest, (), reallocated)
    # Identical relations and membership, but a newly qualifying record-level byte edge.
    newly_linked = split(
        record("a", "DEVELOPMENT", byte=ByteIdentity("SHA-256", "1" * 64, 4)),
        record("b", "EVALUATION", byte=ByteIdentity("SHA-256", "1" * 64, 4)),
    )
    with pytest.raises(Gate1Error, match="FROZEN_SPLIT_CHANGED"):
        validate_frozen_split_unchanged(digest, (), newly_linked)
    validate_frozen_split_unchanged(digest, (), original)


def test_freeze_check_fails_closed_when_membership_is_not_bound():
    # A relations-only comparison cannot observe membership; it must refuse rather than
    # silently certify a frozen version it cannot check.
    with pytest.raises(Gate1Error, match="FROZEN_SPLIT_MEMBERSHIP_UNBOUND"):
        validate_frozen_split_unchanged(SourceRelation.relations_digest(()), ())


def test_source_split_schema_exposes_the_relation_digest_preimage():
    schema = json.loads((Path(__file__).parents[3] / "schemas" / "gate1" / "source_split.v1.json").read_text())
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) <= set(schema["properties"])
    relations_schema = schema["properties"]["relations"]
    assert relations_schema["type"] == "array"
    reference = relations_schema["items"]["$ref"]
    assert reference.startswith("#/$defs/")
    item = schema["$defs"][reference.rsplit("/", 1)[-1]]
    assert item["additionalProperties"] is False
    assert set(item["required"]) == set(item["properties"])
    projected = splits_module._relation_projection(
        SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "MATCHED", .9, "review", None))
    assert set(item["properties"]) == set(projected)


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
    frozen = split(record("a", "DEVELOPMENT"), record("b", "EVALUATION"))
    prior = (SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "MATCHED", .8, "review", None),)
    digest = splits_module.frozen_split_digest(frozen, prior)
    removed = ()
    reclassified = (SourceRelation(occurrence("a"), occurrence("b"), "MATCHED", "AUDIO_OBSERVED", .8, "review", None),)
    for current in (removed, reclassified):
        with pytest.raises(Gate1Error, match="FROZEN_SPLIT_CHANGED"):
            validate_frozen_split_unchanged(digest, current, frozen)
    assert frozen.source_ids == {occurrence("a"), occurrence("b")}
