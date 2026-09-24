"""Closed source-identity and frozen split checks for Gate 1."""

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


def validate_frozen_split_unchanged(frozen_digest: str, current_relations: tuple[SourceRelation, ...]) -> None:
    """Reject any changed, added, removed, or reclassified relation evidence."""
    if not isinstance(frozen_digest, str) or len(frozen_digest) != 64:
        _fail("FROZEN_SPLIT_CHANGED", "frozen relation digest is malformed")
    current = SourceRelation.relations_digest(current_relations)
    if current != frozen_digest:
        _fail("FROZEN_SPLIT_CHANGED", "relation evidence changed; frozen membership cannot be reallocated")
