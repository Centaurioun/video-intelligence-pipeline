"""NT5-P6-T2 partition and leakage governance (Ruling 076 + Ruling 077 closure)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
import math
import re
from types import MappingProxyType
from typing import Mapping

from gate0.identity import digest_json, opaque_id, validate_digest
from gate0.split import relation_components
from vip_fvs.eval_contracts import EvalAssetRecord, EvalRightsRecord

PARTITION_INVENTORY_SCHEMA_VERSION = "vip.eval.partition_inventory.v1"
PARTITION_MANIFEST_SCHEMA_VERSION = "vip.eval.partition_manifest.v4"
VERIFIED_PARTITION_SCHEMA_VERSION = "vip.eval.verified_partition_manifest.v1"
PRIMARY_METRIC_UNIVERSE_SCHEMA_VERSION = "vip.eval.primary_metric_universe.v1"
_VERIFIED_PARTITION_TOKEN = object()
_ASCII_HEX_RE = re.compile(r"^[0-9a-fA-F]+$")


class EvalPartitionName(str, Enum):
    PRIMARY_GROUP_DISJOINT = "PRIMARY_GROUP_DISJOINT"
    PERFORMER_CONFOUND = "PERFORMER_CONFOUND"
    BACKGROUND_CONFOUND = "BACKGROUND_CONFOUND"
    TEMPORAL = "TEMPORAL"
    DUPLICATE_SANITY_CHECK = "DUPLICATE_SANITY_CHECK"


class AssetRole(str, Enum):
    QUERY = "QUERY"
    GALLERY = "GALLERY"
    EXCLUDED = "EXCLUDED"


class QuarantineReason(str, Enum):
    RIGHTS_INELIGIBLE = "RIGHTS_INELIGIBLE"
    UNKNOWN_GROUP = "UNKNOWN_GROUP"
    UNRESOLVED_LINEAGE = "UNRESOLVED_LINEAGE"


def hamming_distance_hex(hex_a: str, hex_b: str) -> int:
    """Pure-function Hamming distance between two equal-length ASCII hex digests."""
    if (
        type(hex_a) is not str
        or type(hex_b) is not str
        or len(hex_a) != len(hex_b)
        or not hex_a
        or not _ASCII_HEX_RE.fullmatch(hex_a)
        or not _ASCII_HEX_RE.fullmatch(hex_b)
    ):
        raise ValueError("hex_a and hex_b must be non-empty equal-length ASCII hexadecimal strings")
    return (int(hex_a, 16) ^ int(hex_b, 16)).bit_count()


def _validate_hex_fingerprint(fp: str, *, bit_length: int | None = None) -> None:
    if type(fp) is not str or not _ASCII_HEX_RE.fullmatch(fp):
        raise ValueError("fingerprint_hex must be a non-empty ASCII hexadecimal string")
    if bit_length is not None and len(fp) != bit_length // 4:
        raise ValueError(f"fingerprint_hex length must be {bit_length // 4} for {bit_length}-bit hash")


@dataclass(frozen=True)
class SupplementalLineageRecord:
    """Minimal T2-specific supplemental metadata for lineage completeness and challenge governance."""

    asset_id: str
    source_content_sha256: str
    derivative_absence_verified: bool
    duplicate_absence_verified: bool
    verified_setting_id: str | None = None
    fingerprint_hex: str | None = None
    fingerprint_algorithm: str = "phash"
    fingerprint_version: str = "v1"

    def __post_init__(self) -> None:
        if type(self.asset_id) is not str or not self.asset_id.strip():
            raise ValueError("asset_id must be a non-empty string")
        if not validate_digest(self.source_content_sha256):
            raise ValueError("source_content_sha256 must be a valid sha256 digest")
        if type(self.derivative_absence_verified) is not bool or type(self.duplicate_absence_verified) is not bool:
            raise TypeError("absence_verified flags must be strict bool")
        if self.verified_setting_id is not None:
            if type(self.verified_setting_id) is not str or not self.verified_setting_id.strip():
                raise ValueError("verified_setting_id must be None or a non-empty string")
        if self.fingerprint_hex is not None:
            _validate_hex_fingerprint(self.fingerprint_hex)
        if type(self.fingerprint_algorithm) is not str or not self.fingerprint_algorithm.strip():
            raise ValueError("fingerprint_algorithm must be a non-empty string")
        if type(self.fingerprint_version) is not str or not self.fingerprint_version.strip():
            raise ValueError("fingerprint_version must be a non-empty string")


@dataclass(frozen=True)
class NearDuplicatePolicy:
    """Versioned diagnostic near-duplicate policy (not semantic ground truth)."""

    algorithm: str
    fingerprint_version: str
    bit_length: int
    hamming_threshold: int
    policy_version: str

    def __post_init__(self) -> None:
        if type(self.bit_length) is not int or self.bit_length <= 0 or self.bit_length % 4 != 0:
            raise ValueError("bit_length must be a positive multiple of 4")
        if type(self.hamming_threshold) is not int or self.hamming_threshold < 0 or self.hamming_threshold > self.bit_length:
            raise ValueError("hamming_threshold must be in [0, bit_length]")
        if (
            type(self.algorithm) is not str
            or not self.algorithm.strip()
            or type(self.fingerprint_version) is not str
            or not self.fingerprint_version.strip()
            or type(self.policy_version) is not str
            or not self.policy_version.strip()
        ):
            raise ValueError("algorithm, fingerprint_version, and policy_version must be non-empty strings")


@dataclass(frozen=True)
class ChallengeDefinition:
    """Explicit challenge pair exception (never enters primary metrics)."""

    partition: EvalPartitionName
    query_id: str
    gallery_id: str
    exception_reason: str

    def __post_init__(self) -> None:
        if not isinstance(self.partition, EvalPartitionName):
            raise TypeError("partition must be EvalPartitionName")
        if self.partition == EvalPartitionName.PRIMARY_GROUP_DISJOINT:
            raise ValueError("ChallengeDefinition cannot target PRIMARY_GROUP_DISJOINT")
        if type(self.query_id) is not str or not self.query_id.strip():
            raise ValueError("query_id must be a non-empty string")
        if type(self.gallery_id) is not str or not self.gallery_id.strip():
            raise ValueError("gallery_id must be a non-empty string")
        if self.query_id == self.gallery_id:
            raise ValueError("challenge self-pair is not allowed")
        if type(self.exception_reason) is not str or not self.exception_reason.strip():
            raise ValueError("exception_reason must be a non-empty string")


@dataclass(frozen=True)
class PartitionInventory:
    """Validated model-free input inventory for T2 partition construction (F77-05)."""

    assets: tuple[EvalAssetRecord, ...]
    rights: tuple[EvalRightsRecord, ...]
    role_assignments: Mapping[str, AssetRole]
    supplemental: tuple[SupplementalLineageRecord, ...]
    near_dup_policy: NearDuplicatePolicy
    challenges: tuple[ChallengeDefinition, ...] = ()

    def __post_init__(self) -> None:
        if type(self.assets) is not tuple:
            raise TypeError("assets must be an immutable tuple")
        if type(self.rights) is not tuple:
            raise TypeError("rights must be an immutable tuple")
        if type(self.supplemental) is not tuple:
            raise TypeError("supplemental must be an immutable tuple")
        if type(self.challenges) is not tuple:
            raise TypeError("challenges must be an immutable tuple")
        if not isinstance(self.near_dup_policy, NearDuplicatePolicy):
            raise TypeError("near_dup_policy must be NearDuplicatePolicy")

        seen_assets: set[str] = set()
        for a in self.assets:
            if not isinstance(a, EvalAssetRecord):
                raise TypeError("assets must contain EvalAssetRecord")
            if a.asset_id in seen_assets:
                raise ValueError(f"duplicate asset_id: {a.asset_id}")
            seen_assets.add(a.asset_id)

        seen_rights: set[str] = set()
        for r in self.rights:
            if not isinstance(r, EvalRightsRecord):
                raise TypeError("rights must contain EvalRightsRecord")
            if r.asset_id not in seen_assets:
                raise ValueError(f"orphan rights record for unknown asset: {r.asset_id}")
            if r.asset_id in seen_rights:
                raise ValueError(f"conflicting/duplicate rights record for {r.asset_id}")
            seen_rights.add(r.asset_id)

        seen_supp: set[str] = set()
        for s in self.supplemental:
            if not isinstance(s, SupplementalLineageRecord):
                raise TypeError("supplemental must contain SupplementalLineageRecord")
            if s.asset_id not in seen_assets:
                raise ValueError(f"orphan supplemental record for unknown asset: {s.asset_id}")
            if s.asset_id in seen_supp:
                raise ValueError(f"duplicate supplemental record for {s.asset_id}")
            seen_supp.add(s.asset_id)

        assets_by_id = {a.asset_id: a for a in self.assets}
        for s in self.supplemental:
            a = assets_by_id[s.asset_id]
            if a.derived_from_asset_id is not None and s.derivative_absence_verified:
                raise ValueError(f"contradictory derivative_absence_verified for {s.asset_id}")
            if a.dup_cluster_id is not None and s.duplicate_absence_verified:
                raise ValueError(f"contradictory duplicate_absence_verified for {s.asset_id}")
            if s.fingerprint_hex is not None:
                if (
                    s.fingerprint_algorithm != self.near_dup_policy.algorithm
                    or s.fingerprint_version != self.near_dup_policy.fingerprint_version
                ):
                    raise ValueError("incompatible fingerprint algorithm/version")
                _validate_hex_fingerprint(s.fingerprint_hex, bit_length=self.near_dup_policy.bit_length)

        if not isinstance(self.role_assignments, Mapping):
            raise TypeError("role_assignments must be a Mapping")
        for aid, role in self.role_assignments.items():
            if aid not in seen_assets:
                raise ValueError(f"unknown asset in role_assignments: {aid}")
            if not isinstance(role, AssetRole):
                raise TypeError(f"invalid role value for {aid}")

        seen_challenges: set[tuple[EvalPartitionName, str, str]] = set()
        for ch in self.challenges:
            if not isinstance(ch, ChallengeDefinition):
                raise TypeError("challenges must contain ChallengeDefinition")
            if ch.query_id not in seen_assets or ch.gallery_id not in seen_assets:
                raise ValueError("challenge participant not in validated asset inventory")
            if self.role_assignments.get(ch.query_id, AssetRole.EXCLUDED) != AssetRole.EXCLUDED:
                raise ValueError(f"challenge-only participant {ch.query_id} cannot hold primary role")
            if self.role_assignments.get(ch.gallery_id, AssetRole.EXCLUDED) != AssetRole.EXCLUDED:
                raise ValueError(f"challenge-only participant {ch.gallery_id} cannot hold primary role")
            key = (ch.partition, ch.query_id, ch.gallery_id)
            if key in seen_challenges:
                raise ValueError(f"duplicate challenge declaration: {key}")
            seen_challenges.add(key)

        object.__setattr__(self, "role_assignments", MappingProxyType(dict(self.role_assignments)))

    @property
    def input_commitment(self) -> str:
        """Canonical complete input-inventory commitment (F77-02)."""
        body = {
            "schema_version": PARTITION_INVENTORY_SCHEMA_VERSION,
            "assets": [
                {
                    "asset_id": a.asset_id,
                    "source_id": a.source_id,
                    "source_revision_id": a.source_revision_id,
                    "occurrence_id": a.occurrence_id,
                    "event_id": a.event_id,
                    "session_id": a.session_id,
                    "performer_group_id": a.performer_group_id,
                    "group_id": a.group_id,
                    "derived_from_asset_id": a.derived_from_asset_id,
                    "dup_cluster_id": a.dup_cluster_id,
                    "exact_dup_sha256": a.exact_dup_sha256,
                }
                for a in sorted(self.assets, key=lambda x: x.asset_id)
            ],
            "rights": [
                {
                    "asset_id": r.asset_id,
                    "eval_eligible": r.eval_eligible,
                    "catalogue_eligible": r.catalogue_eligible,
                    "training_eligible": r.training_eligible,
                    "third_party_processing_eligible": r.third_party_processing_eligible,
                    "minors_excluded": r.minors_excluded,
                    "license_or_grant_ref": r.license_or_grant_ref,
                    "derived_artifact_cleared": r.derived_artifact_cleared,
                    "pii_redacted": r.pii_redacted,
                    "retention_policy_ref": r.retention_policy_ref,
                }
                for r in sorted(self.rights, key=lambda x: x.asset_id)
            ],
            "supplemental": [
                {
                    "asset_id": s.asset_id,
                    "source_content_sha256": s.source_content_sha256,
                    "derivative_absence_verified": s.derivative_absence_verified,
                    "duplicate_absence_verified": s.duplicate_absence_verified,
                    "verified_setting_id": s.verified_setting_id,
                    "fingerprint_hex": s.fingerprint_hex,
                    "fingerprint_algorithm": s.fingerprint_algorithm,
                    "fingerprint_version": s.fingerprint_version,
                }
                for s in sorted(self.supplemental, key=lambda x: x.asset_id)
            ],
            "near_dup_policy": {
                "algorithm": self.near_dup_policy.algorithm,
                "fingerprint_version": self.near_dup_policy.fingerprint_version,
                "bit_length": self.near_dup_policy.bit_length,
                "hamming_threshold": self.near_dup_policy.hamming_threshold,
                "policy_version": self.near_dup_policy.policy_version,
            },
            "role_assignments": {k: v.value for k, v in sorted(self.role_assignments.items())},
            "challenges": [
                {
                    "partition": ch.partition.value,
                    "query_id": ch.query_id,
                    "gallery_id": ch.gallery_id,
                    "exception_reason": ch.exception_reason,
                }
                for ch in sorted(self.challenges, key=lambda x: (x.partition.value, x.query_id, x.gallery_id))
            ],
        }
        return digest_json(body)


@dataclass(frozen=True)
class PartitionManifest:
    """Immutable, canonically digested T2 partition manifest (F77-02)."""

    schema_version: str
    input_commitment: str
    components: Mapping[str, tuple[str, ...]]
    asset_to_component: Mapping[str, str]
    primary_query_ids: tuple[str, ...]
    primary_gallery_ids: tuple[str, ...]
    quarantine_reasons: Mapping[str, QuarantineReason]
    challenge_pairs: Mapping[EvalPartitionName, tuple[tuple[str, str], ...]]
    unavailable_challenges: Mapping[EvalPartitionName, tuple[tuple[str, str, str], ...]]
    manifest_digest: str
    asset_source_occurrences: Mapping[str, tuple[str, str, str | None, str | None]] = field(
        default_factory=lambda: MappingProxyType({}))


@dataclass(frozen=True)
class VerifiedPartitionManifest:
    """Partition content validated against independent input and manifest roots."""

    schema_version: str
    manifest: PartitionManifest
    input_commitment: str
    commitment: str
    _verification_token: object

    def __post_init__(self) -> None:
        if self._verification_token is not _VERIFIED_PARTITION_TOKEN:
            raise ValueError("verified partition must come from the verifier")


class CrosswalkDisposition(str, Enum):
    MAPPED = "MAPPED"
    QUARANTINED = "QUARANTINED"
    MISSING = "MISSING"
    INCOMPATIBLE = "INCOMPATIBLE"
    UNMAPPED = "UNMAPPED"
    AMBIGUOUS = "AMBIGUOUS"


@dataclass(frozen=True)
class AssetMovementCrosswalkEntry:
    asset_id: str
    role: AssetRole
    disposition: CrosswalkDisposition
    movement_instance_ids: tuple[str, ...] = ()
    reason: str | None = None


@dataclass(frozen=True)
class AssetMovementCrosswalk:
    schema_version: str
    entries: tuple[AssetMovementCrosswalkEntry, ...]
    commitment: str


@dataclass(frozen=True)
class PrimaryMetricUniverse:
    schema_version: str
    partition_commitment: str
    annotation_commitment: str
    crosswalk: AssetMovementCrosswalk
    query_movement_instance_ids: tuple[str, ...]
    gallery_movement_instance_ids: tuple[str, ...]
    counts: Mapping[str, int]

    def __post_init__(self) -> None:
        object.__setattr__(self, "counts", MappingProxyType(dict(self.counts)))


def _compute_partition_manifest_digest(manifest: PartitionManifest) -> str:
    body = {
        "schema_version": manifest.schema_version,
        "input_commitment": manifest.input_commitment,
        "components": {k: list(v) for k, v in sorted(manifest.components.items())},
        "asset_to_component": dict(sorted(manifest.asset_to_component.items())),
        "primary_query_ids": list(manifest.primary_query_ids),
        "primary_gallery_ids": list(manifest.primary_gallery_ids),
        "quarantine_reasons": {k: v.value for k, v in sorted(manifest.quarantine_reasons.items())},
        "challenges": {k.value: [list(p) for p in v] for k, v in sorted(manifest.challenge_pairs.items(), key=lambda x: x[0].value)},
        "unavailable_challenges": {k.value: [list(p) for p in v] for k, v in sorted(manifest.unavailable_challenges.items(), key=lambda x: x[0].value)},
        "asset_source_occurrences": {k: list(v) for k, v in sorted((manifest.asset_source_occurrences or {}).items())},
    }
    return digest_json(body)


def verify_partition_manifest_commitment(
    manifest: PartitionManifest,
    *,
    expected_input_commitment: str,
    expected_manifest_digest: str,
) -> bool:
    """Recompute actual manifest content digest and compare against independently supplied commitments (F78-01)."""
    if not isinstance(manifest, PartitionManifest):
        return False
    recomputed = _compute_partition_manifest_digest(manifest)
    return (
        manifest.input_commitment == expected_input_commitment
        and manifest.manifest_digest == expected_manifest_digest
        and recomputed == expected_manifest_digest
    )


def verify_partition_manifest(
    manifest: PartitionManifest,
    *,
    expected_input_commitment: str,
    expected_manifest_digest: str,
) -> VerifiedPartitionManifest:
    """Validate schema and recomputed content against separately supplied commitments."""
    if not isinstance(manifest, PartitionManifest):
        raise ValueError("partition manifest is invalid")
    if manifest.schema_version != PARTITION_MANIFEST_SCHEMA_VERSION:
        raise ValueError("partition manifest schema is incompatible")
    if (not validate_digest(expected_input_commitment) or not validate_digest(expected_manifest_digest)
            or not verify_partition_manifest_commitment(
                manifest, expected_input_commitment=expected_input_commitment,
                expected_manifest_digest=expected_manifest_digest)):
        raise ValueError("partition manifest commitment mismatch")
    ids = set(manifest.asset_to_component)
    if (len(set(manifest.primary_query_ids)) != len(manifest.primary_query_ids)
            or len(set(manifest.primary_gallery_ids)) != len(manifest.primary_gallery_ids)
            or set(manifest.primary_query_ids) & set(manifest.primary_gallery_ids)
            or not set(manifest.primary_query_ids + manifest.primary_gallery_ids) <= ids):
        raise ValueError("partition membership is inconsistent")
    return VerifiedPartitionManifest(VERIFIED_PARTITION_SCHEMA_VERSION, manifest,
        expected_input_commitment, expected_manifest_digest, _VERIFIED_PARTITION_TOKEN)


def derive_primary_metric_universe(verified_partition, verified_annotation):
    """Join committed primary partition assets through verified source bindings to movements."""
    from vip_fvs.eval_contracts import VerifiedMovementAnnotationManifest

    if (not isinstance(verified_partition, VerifiedPartitionManifest)
            or verified_partition.schema_version != VERIFIED_PARTITION_SCHEMA_VERSION
            or verified_partition.manifest.input_commitment != verified_partition.input_commitment
            or _compute_partition_manifest_digest(verified_partition.manifest) != verified_partition.commitment
            or not isinstance(verified_annotation, VerifiedMovementAnnotationManifest)
            or verified_annotation.schema_version != "vip.eval.verified_movement_annotation_manifest.v1"
            or verified_annotation.manifest.manifest_digest != verified_annotation.commitment):
        raise ValueError("verified partition and annotation authorities are required")
    partition = verified_partition.manifest
    annotation = verified_annotation.manifest
    if annotation.schema_version != "vip.eval.movement_annotation_manifest.v3":
        raise ValueError("annotation schema is incompatible")
    assets: dict[str, AssetRole] = {}
    for aid in partition.primary_query_ids:
        assets[aid] = AssetRole.QUERY
    for aid in partition.primary_gallery_ids:
        assets[aid] = AssetRole.GALLERY
    for aid in partition.quarantine_reasons:
        assets.setdefault(aid, AssetRole.EXCLUDED)
    entries: list[AssetMovementCrosswalkEntry] = []
    queries: set[str] = set()
    galleries: set[str] = set()
    counts = {d.value.lower(): 0 for d in CrosswalkDisposition}
    for aid, role in sorted(assets.items()):
        if role == AssetRole.EXCLUDED:
            entry = AssetMovementCrosswalkEntry(aid, role, CrosswalkDisposition.QUARANTINED,
                reason=partition.quarantine_reasons[aid].value)
            counts[entry.disposition.value.lower()] += 1
            entries.append(entry)
            continue
        identity = (partition.asset_source_occurrences or {}).get(aid)
        if identity is None or identity[2] is None or identity[3] is None:
            entry = AssetMovementCrosswalkEntry(aid, role, CrosswalkDisposition.MISSING,
                reason="partition asset lacks source-occurrence identity")
            counts[entry.disposition.value.lower()] += 1
            entries.append(entry)
            continue
        source_id, revision_id, occurrence_id, source_content_sha256 = identity
        occurrence_bindings = [b for b in annotation.source_bindings
            if b.source_id == source_id and b.occurrence_id == occurrence_id]
        candidates = [b for b in occurrence_bindings
            if b.source_revision_id == revision_id and b.source_sha256 == source_content_sha256]
        if not candidates:
            disposition = CrosswalkDisposition.INCOMPATIBLE if occurrence_bindings else CrosswalkDisposition.MISSING
            entry = AssetMovementCrosswalkEntry(aid, role, disposition,
                reason="source-occurrence binding disagrees with partition identity or content digest" if occurrence_bindings
                else "partition asset has no source-occurrence binding")
        else:
            units = [u for b in candidates for u in annotation.movement_units
                if (u.source_id, u.source_sha256, u.source_revision_id, u.occurrence_id, u.stream_index)
                == (b.source_id, b.source_sha256, b.source_revision_id, b.occurrence_id, b.selected_stream_index)]
            unit_ids = tuple(sorted({u.movement_instance_id for u in units}))
            if len(candidates) != 1:
                entry = AssetMovementCrosswalkEntry(aid, role, CrosswalkDisposition.AMBIGUOUS,
                    unit_ids, "multiple source-occurrence bindings")
            elif not units:
                entry = AssetMovementCrosswalkEntry(aid, role, CrosswalkDisposition.UNMAPPED,
                    reason="binding has no movement instance")
            elif len(unit_ids) != 1:
                entry = AssetMovementCrosswalkEntry(aid, role, CrosswalkDisposition.AMBIGUOUS,
                    unit_ids, "source occurrence resolves to multiple movements")
            else:
                entry = AssetMovementCrosswalkEntry(aid, role, CrosswalkDisposition.MAPPED, unit_ids)
                (queries if role == AssetRole.QUERY else galleries).add(unit_ids[0])
        counts[entry.disposition.value.lower()] += 1
        entries.append(entry)
    crosswalk_body = [{"asset_id": e.asset_id, "role": e.role.value,
        "disposition": e.disposition.value, "movement_instance_ids": list(e.movement_instance_ids),
        "reason": e.reason} for e in entries]
    crosswalk = AssetMovementCrosswalk("vip.eval.asset_movement_crosswalk.v1", tuple(entries), digest_json({
        "schema_version": "vip.eval.asset_movement_crosswalk.v1", "entries": crosswalk_body}))
    if queries & galleries:
        raise ValueError("partition-derived query and gallery movement universes overlap")
    return PrimaryMetricUniverse(PRIMARY_METRIC_UNIVERSE_SCHEMA_VERSION,
        verified_partition.commitment, verified_annotation.commitment, crosswalk,
        tuple(sorted(queries)), tuple(sorted(galleries)), counts)


def build_eval_partitions(inventory: PartitionInventory) -> PartitionManifest:
    """Build complete connected-component leakage graph first, then apply rights, quarantine, and roles."""
    assets_by_id = {a.asset_id: a for a in inventory.assets}
    rights_by_id = {r.asset_id: r for r in inventory.rights}
    supp_by_id = {s.asset_id: s for s in inventory.supplemental}

    # 1. Build complete connected-component leakage graph over ALL assets BEFORE filtering.
    all_ids = sorted(assets_by_id.keys())
    edges: list[tuple[str, str]] = []
    buckets: dict[tuple[str, str], list[str]] = defaultdict(list)

    for aid in all_ids:
        a = assets_by_id[aid]
        s = supp_by_id.get(aid)
        buckets[("source_id", a.source_id)].append(aid)
        buckets[("source_revision_id", a.source_revision_id)].append(aid)
        buckets[("exact_dup_sha256", a.exact_dup_sha256)].append(aid)
        if s is not None:
            buckets[("source_content_sha256", s.source_content_sha256)].append(aid)
        if a.occurrence_id is not None:
            buckets[("occurrence_id", a.occurrence_id)].append(aid)
        if a.event_id is not None:
            buckets[("event_id", a.event_id)].append(aid)
        if a.session_id is not None:
            buckets[("session_id", a.session_id)].append(aid)
        if a.performer_group_id is not None:
            buckets[("performer_group_id", a.performer_group_id)].append(aid)
        if a.group_id is not None:
            buckets[("group_id", a.group_id)].append(aid)
        if a.dup_cluster_id is not None:
            buckets[("dup_cluster_id", a.dup_cluster_id)].append(aid)
        if a.derived_from_asset_id is not None:
            if a.derived_from_asset_id in assets_by_id:
                edges.append((aid, a.derived_from_asset_id))
            else:
                # F77-03: group assets sharing the same missing derivative parent
                buckets[("missing_parent", a.derived_from_asset_id)].append(aid)

    for members in buckets.values():
        if len(members) > 1:
            anchor = members[0]
            for other in members[1:]:
                edges.append((anchor, other))

    # Versioned near-duplicate edges
    policy = inventory.near_dup_policy
    fp_items: list[tuple[str, str]] = []
    direct_near_dup_pairs: set[tuple[str, str]] = set()
    for aid in all_ids:
        s = supp_by_id.get(aid)
        if s is not None and s.fingerprint_hex is not None:
            fp_items.append((aid, s.fingerprint_hex))

    for i in range(len(fp_items)):
        id_i, hex_i = fp_items[i]
        for j in range(i + 1, len(fp_items)):
            id_j, hex_j = fp_items[j]
            if hamming_distance_hex(hex_i, hex_j) <= policy.hamming_threshold:
                edges.append((id_i, id_j))
                direct_near_dup_pairs.add((min(id_i, id_j), max(id_i, id_j)))

    raw_components = relation_components(all_ids, edges)
    components: dict[str, tuple[str, ...]] = {}
    asset_to_component: dict[str, str] = {}
    for comp in raw_components:
        cid = opaque_id("comp", {"members": list(comp)})
        components[cid] = comp
        for aid in comp:
            asset_to_component[aid] = cid

    # Identify components with any unresolved lineage (F77-03)
    unresolved_components: set[str] = set()
    for aid in all_ids:
        a = assets_by_id[aid]
        s = supp_by_id.get(aid)
        if a.derived_from_asset_id is not None and a.derived_from_asset_id not in assets_by_id:
            unresolved_components.add(asset_to_component[aid])
        elif a.derived_from_asset_id is None and (s is None or not s.derivative_absence_verified):
            unresolved_components.add(asset_to_component[aid])
        elif a.dup_cluster_id is None and (s is None or not s.duplicate_absence_verified):
            unresolved_components.add(asset_to_component[aid])

    # 2. Apply rights & quarantine AFTER graph construction.
    quarantine_reasons: dict[str, QuarantineReason] = {}
    primary_queries: list[str] = []
    primary_galleries: list[str] = []

    for aid in all_ids:
        a = assets_by_id[aid]
        r = rights_by_id.get(aid)
        role = inventory.role_assignments.get(aid, AssetRole.EXCLUDED)

        if r is None or not r.is_eval_admissible():
            quarantine_reasons[aid] = QuarantineReason.RIGHTS_INELIGIBLE
            continue
        if (
            a.occurrence_id is None
            or a.event_id is None
            or a.session_id is None
            or a.performer_group_id is None
            or a.group_id is None
        ):
            quarantine_reasons[aid] = QuarantineReason.UNKNOWN_GROUP
            continue
        if asset_to_component[aid] in unresolved_components:
            quarantine_reasons[aid] = QuarantineReason.UNRESOLVED_LINEAGE
            continue

        if role == AssetRole.QUERY:
            primary_queries.append(aid)
        elif role == AssetRole.GALLERY:
            primary_galleries.append(aid)

    # 3. Verify zero connected-component overlap between primary query and gallery roles.
    q_comps = {asset_to_component[aid] for aid in primary_queries}
    g_comps = {asset_to_component[aid] for aid in primary_galleries}
    if q_comps & g_comps:
        raise ValueError("primary partition leakage detected across connected components")

    # 4. Validate explicit challenge definitions with universal rights (F77-01, F77-04).
    challenge_map: dict[EvalPartitionName, list[tuple[str, str]]] = defaultdict(list)
    unavailable_map: dict[EvalPartitionName, list[tuple[str, str, str]]] = defaultdict(list)

    for ch in inventory.challenges:
        qr = rights_by_id.get(ch.query_id)
        gr = rights_by_id.get(ch.gallery_id)
        if qr is None or not qr.is_eval_admissible():
            raise ValueError(f"challenge query {ch.query_id} lacks evaluation rights")
        if gr is None or not gr.is_eval_admissible():
            raise ValueError(f"challenge gallery {ch.gallery_id} lacks evaluation rights")

        qa = assets_by_id[ch.query_id]
        ga = assets_by_id[ch.gallery_id]
        qs = supp_by_id.get(ch.query_id)
        gs = supp_by_id.get(ch.gallery_id)

        if ch.partition == EvalPartitionName.PERFORMER_CONFOUND:
            if qa.performer_group_id is None or qa.performer_group_id != ga.performer_group_id:
                raise ValueError("performer-confound requires matching performer_group_id")
            challenge_map[ch.partition].append((ch.query_id, ch.gallery_id))
        elif ch.partition == EvalPartitionName.BACKGROUND_CONFOUND:
            if qs is None or gs is None or qs.verified_setting_id is None or qs.verified_setting_id != gs.verified_setting_id:
                raise ValueError("background-confound requires matching verified_setting_id")
            challenge_map[ch.partition].append((ch.query_id, ch.gallery_id))
        elif ch.partition == EvalPartitionName.TEMPORAL:
            # F77-04: same source_id alone is insufficient; temporal mapping qualification deferred (F76-01/F76-02)
            unavailable_map[ch.partition].append(
                (ch.query_id, ch.gallery_id, "TEMPORAL_CHALLENGE_UNAVAILABLE_DEFERRED_F76_01_F76_02")
            )
        elif ch.partition == EvalPartitionName.DUPLICATE_SANITY_CHECK:
            pair_key = (min(ch.query_id, ch.gallery_id), max(ch.query_id, ch.gallery_id))
            has_exact = qa.exact_dup_sha256 == ga.exact_dup_sha256
            has_cluster = qa.dup_cluster_id is not None and qa.dup_cluster_id == ga.dup_cluster_id
            has_near_dup = pair_key in direct_near_dup_pairs
            if not (has_exact or has_cluster or has_near_dup):
                raise ValueError("duplicate challenge requires direct exact, cluster, or near-duplicate relation")
            challenge_map[ch.partition].append((ch.query_id, ch.gallery_id))

    frozen_challenges = MappingProxyType(
        {k: tuple(sorted(v)) for k, v in sorted(challenge_map.items(), key=lambda x: x[0].value)}
    )
    frozen_unavailable = MappingProxyType(
        {k: tuple(sorted(v)) for k, v in sorted(unavailable_map.items(), key=lambda x: x[0].value)}
    )

    asset_source_occurrences = MappingProxyType({
        a.asset_id: (a.source_id, a.source_revision_id, a.occurrence_id,
            supp_by_id[a.asset_id].source_content_sha256 if a.asset_id in supp_by_id else None)
        for a in inventory.assets
    })

    input_comm = inventory.input_commitment
    result_digest_body = {
        "schema_version": PARTITION_MANIFEST_SCHEMA_VERSION,
        "input_commitment": input_comm,
        "components": {k: list(v) for k, v in sorted(components.items())},
        "asset_to_component": dict(sorted(asset_to_component.items())),
        "primary_query_ids": sorted(primary_queries),
        "primary_gallery_ids": sorted(primary_galleries),
        "quarantine_reasons": {k: v.value for k, v in sorted(quarantine_reasons.items())},
        "challenges": {k.value: [list(p) for p in v] for k, v in frozen_challenges.items()},
        "unavailable_challenges": {k.value: [list(p) for p in v] for k, v in frozen_unavailable.items()},
        "asset_source_occurrences": {k: list(v) for k, v in sorted(asset_source_occurrences.items())},
    }

    return PartitionManifest(
        schema_version=PARTITION_MANIFEST_SCHEMA_VERSION,
        input_commitment=input_comm,
        components=MappingProxyType(components),
        asset_to_component=MappingProxyType(asset_to_component),
        primary_query_ids=tuple(sorted(primary_queries)),
        primary_gallery_ids=tuple(sorted(primary_galleries)),
        quarantine_reasons=MappingProxyType(quarantine_reasons),
        challenge_pairs=frozen_challenges,
        unavailable_challenges=frozen_unavailable,
        manifest_digest=digest_json(result_digest_body),
        asset_source_occurrences=asset_source_occurrences,
    )
