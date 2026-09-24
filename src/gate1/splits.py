"""Closed source-identity and frozen split checks for Gate 1."""

import re
from dataclasses import dataclass

from .canonical import sha256_hex
from .errors import ErrorCode, Gate1Error
from .types import ByteIdentity, LeakageGroupId, SourceOccurrenceId, SourceRevisionId


def _fail(code: str, detail: str) -> None:
    # ErrorCode is a deliberately shared vocabulary. Keep Gate-1-specific codes
    # in the detail until the shared error contract is separately converged.
    raise Gate1Error(ErrorCode.INVALID_DOMAIN_VALUE, f"{code}: {detail}")


@dataclass(frozen=True, slots=True)
class SourceRecord:
    occurrence_id: SourceOccurrenceId
    revision_id: SourceRevisionId
    byte_identity: ByteIdentity | None
    leakage_groups: tuple[LeakageGroupId, ...]
    split: str
    custody: str = "UNKNOWN"
    canonicality: str = "UNKNOWN"

    def __post_init__(self) -> None:
        if self.split not in {"DEVELOPMENT", "EVALUATION"}:
            _fail("INVALID_SPLIT_MEMBERSHIP", "split must be DEVELOPMENT or EVALUATION")
        if self.custody not in {"UNKNOWN", "OBSERVED", "VERIFIED"}:
            _fail("INVALID_SOURCE_RECORD", "custody is an independent closed source property")
        if self.canonicality not in {"UNKNOWN", "CANONICAL", "NONCANONICAL"}:
            _fail("INVALID_SOURCE_RECORD", "canonicality is an independent closed source property")
        if len(set(self.leakage_groups)) != len(self.leakage_groups):
            _fail("INVALID_SOURCE_RECORD", "duplicate leakage-group membership")


@dataclass(frozen=True, slots=True)
class RelationDeclaration:
    """A preregistered rule that can turn a relation into a split edge."""

    relation_class: str
    evidence_class: str
    threshold: float | None
    review_rule: str | None


@dataclass(frozen=True, slots=True)
class SourceRelation:
    left: SourceOccurrenceId
    right: SourceOccurrenceId
    relation_class: str
    evidence_class: str
    threshold: float | None
    review_rule: str | None
    declaration: RelationDeclaration | None

    def __post_init__(self) -> None:
        if self.left == self.right:
            _fail("INVALID_SOURCE_RELATION", "relation endpoints must be distinct occurrences")

    @staticmethod
    def relations_digest(relations: tuple["SourceRelation", ...]) -> str:
        """Bind a split to the complete ordered relation/evidence state."""
        return sha256_hex([_relation_projection(relation) for relation in relations])


@dataclass(frozen=True, slots=True)
class FrozenSplit:
    records: tuple[SourceRecord, ...]

    @property
    def source_ids(self) -> frozenset[SourceOccurrenceId]:
        return frozenset(record.occurrence_id for record in self.records)


def _relation_projection(relation: SourceRelation) -> dict[str, object]:
    declaration = relation.declaration
    return {
        "left": str(relation.left),
        "right": str(relation.right),
        "relation_class": relation.relation_class,
        "evidence_class": relation.evidence_class,
        "threshold": relation.threshold,
        "review_rule": relation.review_rule,
        "declaration": None if declaration is None else {
            "relation_class": declaration.relation_class,
            "evidence_class": declaration.evidence_class,
            "threshold": declaration.threshold,
            "review_rule": declaration.review_rule,
        },
    }


def _crosses(left: SourceRecord, right: SourceRecord) -> bool:
    return left.split != right.split


def _qualifying_edge_projection(split: "FrozenSplit") -> list[dict[str, object]]:
    """Record-level byte/leakage-group edges that qualify as leakage constraints.

    These are discovered from frozen record evidence rather than from a relation
    declaration, so a newly qualifying edge must invalidate a frozen split version.
    """
    edges: list[dict[str, object]] = []
    records = sorted(split.records, key=lambda item: str(item.occurrence_id))
    for index, left in enumerate(records):
        for right in records[index + 1:]:
            if not _crosses(left, right):
                continue
            if left.byte_identity is not None and left.byte_identity == right.byte_identity:
                edges.append({
                    "left": str(left.occurrence_id), "right": str(right.occurrence_id),
                    "class": "EXACT_BYTES",
                })
            shared = sorted(set(left.leakage_groups) & set(right.leakage_groups), key=str)
            if shared:
                edges.append({
                    "left": str(left.occurrence_id), "right": str(right.occurrence_id),
                    "class": "LEAKAGE_GROUP", "groups": [str(group) for group in shared],
                })
    return edges


def frozen_split_state(split: "FrozenSplit", relations: tuple[SourceRelation, ...]) -> dict[str, object]:
    """The complete frozen state: membership, declared relations, and qualifying edges."""
    return {
        "members": [
            {"occurrence_id": str(record.occurrence_id), "revision_id": str(record.revision_id), "split": record.split}
            for record in sorted(split.records, key=lambda item: str(item.occurrence_id))
        ],
        "relations": [_relation_projection(relation) for relation in relations],
        "qualifying_edges": _qualifying_edge_projection(split),
    }


def frozen_split_digest(split: "FrozenSplit", relations: tuple[SourceRelation, ...]) -> str:
    """Digest binding a split version to its membership and complete edge evidence."""
    return sha256_hex(frozen_split_state(split, relations))


def _is_declared_leakage(relation: SourceRelation) -> bool:
    if relation.relation_class == "DISJOINT":
        return False
    if relation.relation_class == "EXACT_BYTES":
        return True
    declaration = relation.declaration
    if declaration is None:
        return False
    if (
        declaration.relation_class != relation.relation_class
        or declaration.evidence_class != relation.evidence_class
        or declaration.threshold != relation.threshold
        or declaration.review_rule != relation.review_rule
        or not declaration.relation_class
        or not declaration.evidence_class
        or declaration.threshold is None
        or not 0 <= declaration.threshold <= 1
        or not declaration.review_rule
    ):
        _fail("INVALID_SOURCE_RELATION", "preregistered relation class, evidence, threshold and review rule must match")
    return True


def validate_split(split: FrozenSplit, relations: tuple[SourceRelation, ...]) -> None:
    """Reject unresolved, contradictory, or cross-split identity/leakage links."""
    records = split.records
    by_id: dict[SourceOccurrenceId, SourceRecord] = {}
    for record in records:
        if record.occurrence_id in by_id:
            _fail("INVALID_SPLIT_MEMBERSHIP", "occurrence membership must be unique")
        by_id[record.occurrence_id] = record
    if not records or {r.split for r in records} != {"DEVELOPMENT", "EVALUATION"}:
        _fail("INVALID_SPLIT_MEMBERSHIP", "both development and evaluation membership are required")

    pairs: dict[frozenset[SourceOccurrenceId], set[str]] = {}
    for relation in relations:
        if relation.left not in by_id or relation.right not in by_id:
            _fail("INVALID_SOURCE_RELATION", "relation references an occurrence outside frozen membership")
        if relation.evidence_class not in {
            "MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"
        }:
            _fail("UNKNOWN_SOURCE_EVIDENCE", "unknown or unavailable evidence cannot establish disjointness")
        if relation.relation_class == "EXACT_BYTES" and relation.evidence_class != "MEASURED":
            _fail("UNKNOWN_SOURCE_EVIDENCE", "exact-byte equality requires measured digest evidence")
        if relation.relation_class == "EXACT_BYTES":
            left_record, right_record = by_id[relation.left], by_id[relation.right]
            if (
                left_record.byte_identity is None
                or right_record.byte_identity is None
                or left_record.byte_identity != right_record.byte_identity
            ):
                _fail("CONTRADICTORY_SOURCE_EVIDENCE",
                      "EXACT_BYTES requires identical algorithm, digest and byte count on both endpoints")
        if relation.relation_class == "MATCHED" and relation.evidence_class != "MATCHED":
            _fail("INVALID_SOURCE_RELATION", "MATCHED relation must retain MATCHED evidence class")
        pair = frozenset((relation.left, relation.right))
        if relation.relation_class == "DISJOINT":
            if relation.evidence_class != "MEASURED":
                _fail("UNKNOWN_SOURCE_EVIDENCE", "disjointness requires measured evidence")
            pairs.setdefault(pair, set()).add("DISJOINT")
        elif relation.relation_class in {"EXACT_BYTES", "MATCHED"} or relation.declaration is not None:
            if _is_declared_leakage(relation):
                pairs.setdefault(pair, set()).add("LEAKAGE")
        else:
            _fail("INVALID_SOURCE_RELATION", "non-leakage relation class requires an explicit preregistration")

    for classes in pairs.values():
        if classes == {"DISJOINT", "LEAKAGE"}:
            _fail("CONTRADICTORY_SOURCE_EVIDENCE", "same occurrence pair is both disjoint and linked")

    for relation in relations:
        left, right = by_id[relation.left], by_id[relation.right]
        if (
            relation.relation_class == "DISJOINT"
            and left.byte_identity is not None
            and left.byte_identity == right.byte_identity
        ):
            _fail("CONTRADICTORY_SOURCE_EVIDENCE", "declared disjointness conflicts with exact byte identity")

    ids = tuple(by_id)
    for index, left_id in enumerate(ids):
        left = by_id[left_id]
        for right_id in ids[index + 1:]:
            right = by_id[right_id]
            if not _crosses(left, right):
                continue
            if left.byte_identity is not None and left.byte_identity == right.byte_identity:
                _fail("SOURCE_SPLIT_LEAKAGE", "equal algorithm, digest and byte count cross development/evaluation")
            if set(left.leakage_groups).intersection(right.leakage_groups):
                _fail("SOURCE_SPLIT_LEAKAGE", "declared leakage group crosses development/evaluation")

    for relation in relations:
        if relation.relation_class == "DISJOINT":
            continue
        if _is_declared_leakage(relation) and _crosses(by_id[relation.left], by_id[relation.right]):
            _fail("SOURCE_SPLIT_LEAKAGE", f"preregistered {relation.relation_class} edge crosses split")


def validate_frozen_split_unchanged(
    frozen_digest: str,
    current_relations: tuple[SourceRelation, ...],
    split: "FrozenSplit | None" = None,
) -> None:
    """Reject any changed, added, removed, or reclassified membership or edge evidence.

    Membership binding requires the frozen split itself. A relations-only comparison
    cannot observe a reallocated or newly linked source, so it fails closed instead of
    silently certifying a version it cannot check.
    """
    if not isinstance(frozen_digest, str) or re.fullmatch(r"[0-9a-f]{64}", frozen_digest) is None:
        _fail("FROZEN_SPLIT_CHANGED", "frozen relation digest is malformed")
    if split is None:
        _fail("FROZEN_SPLIT_MEMBERSHIP_UNBOUND", "frozen membership must be supplied to detect reallocation")
    if frozen_split_digest(split, current_relations) != frozen_digest:
        _fail("FROZEN_SPLIT_CHANGED", "relation evidence changed; frozen membership cannot be reallocated")
