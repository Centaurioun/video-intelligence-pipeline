"""NT5-P6-T2 partition and leakage governance (Ruling 076)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from gate0.identity import digest_json, opaque_id, validate_digest
from gate0.split import relation_components
from vip_fvs.eval_contracts import EvalAssetRecord, EvalRightsRecord

PARTITION_MANIFEST_SCHEMA_VERSION = "vip.eval.partition_manifest.v1"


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
    """Pure-function Hamming distance between two equal-length hex digests (adapted from dataset_workbench.dedup)."""
    if type(hex_a) is not str or type(hex_b) is not str or len(hex_a) != len(hex_b) or not hex_a:
        raise ValueError("hex_a and hex_b must be non-empty equal-length hex strings")
    return (int(hex_a, 16) ^ int(hex_b, 16)).bit_count()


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
        if not self.algorithm or not self.fingerprint_version or not self.policy_version:
            raise ValueError("algorithm, fingerprint_version, and policy_version must be non-empty")


@dataclass(frozen=True)
class ChallengeDefinition:
    """Explicit challenge pair exception (never enters primary metrics)."""

    partition: EvalPartitionName
    query_id: str
    gallery_id: str
    exception_reason: str

    def __post_init__(self) -> None:
        if self.partition == EvalPartitionName.PRIMARY_GROUP_DISJOINT:
            raise ValueError("ChallengeDefinition cannot target PRIMARY_GROUP_DISJOINT")
        if not self.query_id or not self.gallery_id or not self.exception_reason:
            raise ValueError("query_id, gallery_id, and exception_reason must be non-empty")


@dataclass(frozen=True)
class PartitionInventory:
    """Validated model-free input inventory for T2 partition construction."""

    assets: tuple[EvalAssetRecord, ...]
    rights: tuple[EvalRightsRecord, ...]
    role_assignments: Mapping[str, AssetRole]
    supplemental: tuple[SupplementalLineageRecord, ...]
    near_dup_policy: NearDuplicatePolicy
    challenges: tuple[ChallengeDefinition, ...] = ()

    def __post_init__(self) -> None:
        seen_assets: set[str] = set()
        for a in self.assets:
            if a.asset_id in seen_assets:
                raise ValueError(f"duplicate asset_id: {a.asset_id}")
            seen_assets.add(a.asset_id)

        seen_rights: set[str] = set()
        for r in self.rights:
            if r.asset_id in seen_rights:
                raise ValueError(f"conflicting/duplicate rights record for {r.asset_id}")
            seen_rights.add(r.asset_id)

        object.__setattr__(self, "role_assignments", MappingProxyType(dict(self.role_assignments)))


@dataclass(frozen=True)
class PartitionManifest:
    """Immutable, canonically digested T2 partition manifest."""

    schema_version: str
    components: Mapping[str, tuple[str, ...]]
    asset_to_component: Mapping[str, str]
    primary_query_ids: tuple[str, ...]
    primary_gallery_ids: tuple[str, ...]
    quarantine_reasons: Mapping[str, QuarantineReason]
    challenge_pairs: Mapping[EvalPartitionName, tuple[tuple[str, str], ...]]
    manifest_digest: str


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
        if a.derived_from_asset_id is not None and a.derived_from_asset_id in assets_by_id:
            edges.append((aid, a.derived_from_asset_id))

    for members in buckets.values():
        if len(members) > 1:
            anchor = members[0]
            for other in members[1:]:
                edges.append((anchor, other))

    # Versioned near-duplicate edges
    policy = inventory.near_dup_policy
    expected_hex_len = policy.bit_length // 4
    fp_items: list[tuple[str, str]] = []
    for aid in all_ids:
        s = supp_by_id.get(aid)
        if s is not None and s.fingerprint_hex is not None:
            if s.fingerprint_algorithm != policy.algorithm or s.fingerprint_version != policy.fingerprint_version:
                raise ValueError("incompatible fingerprint algorithm/version")
            if len(s.fingerprint_hex) != expected_hex_len:
                raise ValueError("incompatible fingerprint bit length")
            fp_items.append((aid, s.fingerprint_hex))

    for i in range(len(fp_items)):
        id_i, hex_i = fp_items[i]
        for j in range(i + 1, len(fp_items)):
            id_j, hex_j = fp_items[j]
            if hamming_distance_hex(hex_i, hex_j) <= policy.hamming_threshold:
                edges.append((id_i, id_j))

    raw_components = relation_components(all_ids, edges)
    components: dict[str, tuple[str, ...]] = {}
    asset_to_component: dict[str, str] = {}
    for comp in raw_components:
        cid = opaque_id("comp", {"members": list(comp)})
        components[cid] = comp
        for aid in comp:
            asset_to_component[aid] = cid

    # 2. Apply rights & quarantine AFTER graph construction.
    quarantine_reasons: dict[str, QuarantineReason] = {}
    primary_queries: list[str] = []
    primary_galleries: list[str] = []

    for aid in all_ids:
        a = assets_by_id[aid]
        r = rights_by_id.get(aid)
        s = supp_by_id.get(aid)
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
        if a.derived_from_asset_id is not None and a.derived_from_asset_id not in assets_by_id:
            quarantine_reasons[aid] = QuarantineReason.UNRESOLVED_LINEAGE
            continue
        if a.derived_from_asset_id is None and (s is None or not s.derivative_absence_verified):
            quarantine_reasons[aid] = QuarantineReason.UNRESOLVED_LINEAGE
            continue
        if a.dup_cluster_id is None and (s is None or not s.duplicate_absence_verified):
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

    # 4. Validate explicit challenge definitions.
    challenge_map: dict[EvalPartitionName, list[tuple[str, str]]] = defaultdict(list)
    for ch in inventory.challenges:
        qa = assets_by_id[ch.query_id]
        ga = assets_by_id[ch.gallery_id]
        qs = supp_by_id.get(ch.query_id)
        gs = supp_by_id.get(ch.gallery_id)
        if ch.partition == EvalPartitionName.PERFORMER_CONFOUND:
            if qa.performer_group_id is None or qa.performer_group_id != ga.performer_group_id:
                raise ValueError("performer-confound requires matching performer_group_id")
        elif ch.partition == EvalPartitionName.BACKGROUND_CONFOUND:
            if qs is None or gs is None or qs.verified_setting_id is None or qs.verified_setting_id != gs.verified_setting_id:
                raise ValueError("background-confound requires matching verified_setting_id")
        elif ch.partition == EvalPartitionName.TEMPORAL:
            if qa.source_id != ga.source_id:
                raise ValueError("temporal challenge requires matching source_id")
        elif ch.partition == EvalPartitionName.DUPLICATE_SANITY_CHECK:
            if qa.dup_cluster_id is None or qa.dup_cluster_id != ga.dup_cluster_id:
                if qa.exact_dup_sha256 != ga.exact_dup_sha256:
                    raise ValueError("duplicate challenge requires duplicate provenance")
        challenge_map[ch.partition].append((ch.query_id, ch.gallery_id))

    frozen_challenges = MappingProxyType(
        {k: tuple(sorted(v)) for k, v in sorted(challenge_map.items(), key=lambda x: x[0].value)}
    )

    digest_body = {
        "schema_version": PARTITION_MANIFEST_SCHEMA_VERSION,
        "components": {k: list(v) for k, v in sorted(components.items())},
        "primary_query_ids": sorted(primary_queries),
        "primary_gallery_ids": sorted(primary_galleries),
        "quarantine_reasons": {k: v.value for k, v in sorted(quarantine_reasons.items())},
        "challenges": {k.value: [list(p) for p in v] for k, v in frozen_challenges.items()},
        "near_dup_policy": {
            "algorithm": policy.algorithm,
            "fingerprint_version": policy.fingerprint_version,
            "bit_length": policy.bit_length,
            "hamming_threshold": policy.hamming_threshold,
            "policy_version": policy.policy_version,
        },
        "rights": [
            {"asset_id": r.asset_id, "eval_eligible": r.eval_eligible}
            for r in sorted(inventory.rights, key=lambda x: x.asset_id)
        ],
        "roles": {k: v.value for k, v in sorted(inventory.role_assignments.items())},
    }

    return PartitionManifest(
        schema_version=PARTITION_MANIFEST_SCHEMA_VERSION,
        components=MappingProxyType(components),
        asset_to_component=MappingProxyType(asset_to_component),
        primary_query_ids=tuple(sorted(primary_queries)),
        primary_gallery_ids=tuple(sorted(primary_galleries)),
        quarantine_reasons=MappingProxyType(quarantine_reasons),
        challenge_pairs=frozen_challenges,
        manifest_digest=digest_json(digest_body),
    )
