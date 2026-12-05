"""MNRL-safe train triplet mining (STRICT positives, easy negatives, 3-tier hard negatives) & batch packing."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
import sqlite3
from types import MappingProxyType
from typing import Mapping, Sequence

from eg2_research.contracts import TripletRecord
from eg2_research.ft0_package import validate_mnrl_batches
from gate0.identity import opaque_id

from dataset_workbench.consensus import ConsensusConfig, compute_panel_consensus
from dataset_workbench.profiles import DomainProfile
from dataset_workbench.queue import build_followup_and_audit_queue
from dataset_workbench.splitting import SplitAssignment

_EASY_NEGATIVE_CONCEPTS: frozenset[str] = frozenset(
    {"danse_non_ballet", "aucun_indice_de_ballet"}
)
_HARD_NEGATIVE_TIER2_FAMILIES: frozenset[str] = frozenset(
    {"setting_garment", "static_pose", "dynamic_motion", "object"}
)
_EXCLUDED_ANCHOR_FAMILIES: frozenset[str] = frozenset({"unknown", "non_ballet"})
_NEGATIVE_CATEGORY_ORDER: tuple[str, ...] = (
    "hard_negative_ontology_confusion",
    "hard_negative_shortcut_trap",
    "hard_negative_verified_absent",
    "easy_negative",
)


@dataclass(frozen=True)
class CuratedTripletPlan:
    """Train-only MNRL triplet plan with conflict-free packed batch verification."""

    triplets: tuple[TripletRecord, ...]
    packed_batches: Mapping[int, list[list[TripletRecord]]]
    positive_count: int
    easy_negative_count: int
    hard_negative_count: int
    recalibration_halted: bool = False
    halted_concepts: tuple[str, ...] = ()
    unanimous_audit_error_rate: float | None = None


def _triplets_compatible(
    candidate: TripletRecord,
    batch: Sequence[TripletRecord],
    *,
    sample_positive_concepts: Mapping[str, AbstractSet[str]],
    sample_unknown_concepts: Mapping[str, AbstractSet[str]],
) -> bool:
    for existing in batch:
        if candidate.concept_id == existing.concept_id:
            return False
        if candidate.positive_sample_id == existing.positive_sample_id:
            return False
        for other_sid in (existing.positive_sample_id, existing.negative_sample_id):
            if candidate.concept_id in sample_positive_concepts.get(other_sid, ()):
                return False
            if candidate.concept_id in sample_unknown_concepts.get(other_sid, ()):
                return False
        for other_sid in (candidate.positive_sample_id, candidate.negative_sample_id):
            if existing.concept_id in sample_positive_concepts.get(other_sid, ()):
                return False
            if existing.concept_id in sample_unknown_concepts.get(other_sid, ()):
                return False
    return True


def _find_conflict_free_batch(
    remaining: Sequence[TripletRecord],
    target_size: int,
    *,
    sample_positive_concepts: Mapping[str, AbstractSet[str]],
    sample_unknown_concepts: Mapping[str, AbstractSet[str]],
    max_steps: int = 5000,
) -> list[TripletRecord] | None:
    if target_size <= 0 or not remaining:
        return None
    by_concept: dict[str, list[TripletRecord]] = defaultdict(list)
    for t in remaining:
        by_concept[t.concept_id].append(t)
    if len(by_concept) < target_size:
        return None

    ordered_concepts = sorted(
        by_concept.keys(),
        key=lambda cid: (-len(by_concept[cid]), cid),
    )
    steps = 0

    def _search(
        c_idx: int,
        chosen: list[TripletRecord],
        used_positives: set[str],
    ) -> list[TripletRecord] | None:
        nonlocal steps
        if len(chosen) == target_size:
            return list(chosen)
        if c_idx >= len(ordered_concepts):
            return None
        if len(chosen) + (len(ordered_concepts) - c_idx) < target_size:
            return None
        if steps >= max_steps:
            return None

        cid = ordered_concepts[c_idx]
        for cand in by_concept[cid]:
            if steps >= max_steps:
                break
            steps += 1
            if cand.positive_sample_id in used_positives:
                continue
            if not _triplets_compatible(
                cand,
                chosen,
                sample_positive_concepts=sample_positive_concepts,
                sample_unknown_concepts=sample_unknown_concepts,
            ):
                continue
            chosen.append(cand)
            used_positives.add(cand.positive_sample_id)
            res = _search(c_idx + 1, chosen, used_positives)
            if res is not None:
                return res
            used_positives.remove(cand.positive_sample_id)
            chosen.pop()

        return _search(c_idx + 1, chosen, used_positives)

    return _search(0, [], set())


def _pack_conflict_free_batches(
    triplets: Sequence[TripletRecord],
    target_batch_size: int,
    *,
    sample_positive_concepts: Mapping[str, AbstractSet[str]],
    sample_unknown_concepts: Mapping[str, AbstractSet[str]],
) -> tuple[list[list[TripletRecord]], list[TripletRecord]]:
    if not triplets or target_batch_size <= 1:
        return ([[t] for t in triplets], []) if target_batch_size == 1 else ([], list(triplets))

    remaining = list(triplets)
    packed: list[list[TripletRecord]] = []

    while remaining:
        batch = _find_conflict_free_batch(
            remaining,
            target_batch_size,
            sample_positive_concepts=sample_positive_concepts,
            sample_unknown_concepts=sample_unknown_concepts,
        )
        if batch is None:
            break
        packed.append(batch)
        chosen_ids = {t.triplet_id for t in batch}
        remaining = [t for t in remaining if t.triplet_id not in chosen_ids]

    if remaining:
        distinct_cids = len({t.concept_id for t in remaining})
        max_rem = min(target_batch_size - 1, distinct_cids)
        for k in range(max_rem, 0, -1):
            rem_batch = _find_conflict_free_batch(
                remaining,
                k,
                sample_positive_concepts=sample_positive_concepts,
                sample_unknown_concepts=sample_unknown_concepts,
            )
            if rem_batch is not None:
                packed.append(rem_batch)
                chosen_ids = {t.triplet_id for t in rem_batch}
                remaining = [t for t in remaining if t.triplet_id not in chosen_ids]
                break

    return packed, remaining


def _classify_negative_type(
    profile: DomainProfile,
    *,
    target_concept_id: str,
    neg_positive_concepts: AbstractSet[str],
) -> str:
    target_spec = profile.concept_by_id(target_concept_id)
    if set(target_spec.hard_negatives) & set(neg_positive_concepts):
        return "hard_negative_ontology_confusion"
    if _EASY_NEGATIVE_CONCEPTS & set(neg_positive_concepts):
        return "easy_negative"
    for other_cid in neg_positive_concepts:
        if other_cid == target_concept_id:
            continue
        try:
            other_spec = profile.concept_by_id(other_cid)
        except KeyError:
            continue
        if other_spec.family in _HARD_NEGATIVE_TIER2_FAMILIES:
            return "hard_negative_shortcut_trap"
    return "hard_negative_verified_absent"


def generate_mnrl_candidates(
    db: sqlite3.Connection,
    profile: DomainProfile,
    split_assignment: SplitAssignment,
    *,
    mnrl_batch_size: int = 4,
    consensus_config: ConsensusConfig | None = None,
    require_training_rights: bool = False,
    audit_seed: str | int = "audit_v1",
    enforce_audit_stop_trigger: bool = True,
) -> CuratedTripletPlan:
    """Mine train-only STRICT positives, easy negatives, and 3-tier verified IRRELEVANT hard negatives."""
    if isinstance(mnrl_batch_size, bool) or not isinstance(mnrl_batch_size, int) or mnrl_batch_size < 1:
        raise ValueError("mnrl_batch_size must be a positive integer")
    if isinstance(audit_seed, bool) or not isinstance(audit_seed, (str, int)):
        raise ValueError("audit_seed must be str or int")
    if not isinstance(enforce_audit_stop_trigger, bool):
        raise ValueError("enforce_audit_stop_trigger must be a bool")

    train_asset_ids = sorted(
        aid
        for aid, split_name in split_assignment.split_by_sample_id.items()
        if split_name == "train"
    )
    if require_training_rights and train_asset_ids:
        rights_rows = db.execute(
            """
            SELECT asset_id, training_eligible, minors_excluded,
                   derived_artifact_cleared, retention_deletion_ref
            FROM asset_rights
            """
        ).fetchall()
        rights_ok = {
            str(r[0])
            for r in rights_rows
            if bool(r[1]) and bool(r[2]) and bool(r[3]) and bool(r[4])
        }
        train_asset_ids = [aid for aid in train_asset_ids if aid in rights_ok]

    if not train_asset_ids:
        empty_batches: dict[int, list[list[TripletRecord]]] = {1: []}
        if mnrl_batch_size > 1:
            empty_batches[mnrl_batch_size] = []
        return CuratedTripletPlan(
            triplets=(),
            packed_batches=MappingProxyType(empty_batches),
            positive_count=0,
            easy_negative_count=0,
            hard_negative_count=0,
        )

    still_concepts = profile.still_frame_concepts()
    cfg = consensus_config if consensus_config is not None else ConsensusConfig()
    consensus_report = compute_panel_consensus(
        db,
        profile,
        config=cfg,
        asset_ids=train_asset_ids,
        concept_ids=still_concepts,
    )

    state_by_pair: dict[tuple[str, str], str] = {}
    observed_concepts: set[str] = set()
    for cell in consensus_report.cells:
        observed_concepts.add(cell.concept_id)
        if cell.consensus_status == "AI_CONSENSUS_PROVISIONAL":
            state_by_pair[(cell.asset_id, cell.concept_id)] = cell.consensus_relevance
        elif cell.consensus_status == "UNKNOWN" and cell.consensus_relevance == "UNJUDGED":
            state_by_pair[(cell.asset_id, cell.concept_id)] = "UNJUDGED"
        else:
            state_by_pair[(cell.asset_id, cell.concept_id)] = "UNKNOWN"

    train_set = set(train_asset_ids)
    still_set = set(still_concepts)
    adj_rows = db.execute(
        """
        SELECT asset_id, concept_id, relevance_state
        FROM human_adjudications
        ORDER BY created_at ASC, rowid ASC
        """
    ).fetchall()
    for aid_raw, cid_raw, rel_raw in adj_rows:
        aid = str(aid_raw)
        cid = str(cid_raw)
        if aid in train_set and cid in still_set:
            state_by_pair[(aid, cid)] = str(rel_raw)
            observed_concepts.add(cid)

    active_concepts = [cid for cid in still_concepts if cid in observed_concepts]

    recalibration_halted = False
    halted_concepts: tuple[str, ...] = ()
    unanimous_audit_error_rate: float | None = None
    halted_concept_set: set[str] = set()
    if enforce_audit_stop_trigger:
        queue_report = build_followup_and_audit_queue(
            db,
            profile,
            audit_seed=audit_seed,
            config=cfg,
        )
        unanimous_audit_error_rate = queue_report.unanimous_error_rate
        if (
            unanimous_audit_error_rate is not None
            and unanimous_audit_error_rate > cfg.stop_trigger_overall_error
        ):
            halted_batches: dict[int, list[list[TripletRecord]]] = {1: []}
            if mnrl_batch_size > 1:
                halted_batches[mnrl_batch_size] = []
            return CuratedTripletPlan(
                triplets=(),
                packed_batches=MappingProxyType(halted_batches),
                positive_count=0,
                easy_negative_count=0,
                hard_negative_count=0,
                recalibration_halted=True,
                halted_concepts=tuple(active_concepts),
                unanimous_audit_error_rate=unanimous_audit_error_rate,
            )
        if queue_report.recalibration_concepts:
            recalibration_halted = True
            halted_concepts = tuple(queue_report.recalibration_concepts)
            halted_concept_set = set(halted_concepts)

    pos_map: dict[str, set[str]] = defaultdict(set)
    unk_map: dict[str, set[str]] = defaultdict(set)
    neg_map: dict[str, set[str]] = defaultdict(set)

    for aid in train_asset_ids:
        for cid in active_concepts:
            rel = state_by_pair.get((aid, cid), "UNJUDGED")
            if rel in ("STRICT", "BROAD_ONLY"):
                pos_map[aid].add(cid)
            elif rel == "IRRELEVANT":
                neg_map[aid].add(cid)
            else:
                unk_map[aid].add(cid)

    sample_positive_concepts = {aid: frozenset(cids) for aid, cids in pos_map.items()}
    sample_unknown_concepts = {aid: frozenset(cids) for aid, cids in unk_map.items()}
    sample_negative_concepts = {aid: frozenset(cids) for aid, cids in neg_map.items()}

    mined_triplets: list[TripletRecord] = []
    seen_triplet_keys: set[tuple[str, str, str]] = set()

    for cid in active_concepts:
        if cid in halted_concept_set:
            continue
        spec = profile.concept_by_id(cid)
        if spec.family in _EXCLUDED_ANCHOR_FAMILIES:
            continue

        # STRICT positives only — BROAD_ONLY and UNKNOWN/UNJUDGED are strictly excluded.
        strict_positives = [
            aid
            for aid in train_asset_ids
            if state_by_pair.get((aid, cid)) == "STRICT"
        ]
        # Verified IRRELEVANT negatives only — BROAD_ONLY and UNKNOWN/UNJUDGED are strictly excluded.
        verified_negatives = [
            aid
            for aid in train_asset_ids
            if state_by_pair.get((aid, cid)) == "IRRELEVANT"
        ]
        if not strict_positives or not verified_negatives:
            continue

        negs_by_type: dict[str, list[str]] = defaultdict(list)
        for neg_id in verified_negatives:
            hn_type = _classify_negative_type(
                profile,
                target_concept_id=cid,
                neg_positive_concepts=sample_positive_concepts.get(neg_id, frozenset()),
            )
            negs_by_type[hn_type].append(neg_id)

        for pos_idx, pos_id in enumerate(strict_positives):
            for hn_type in _NEGATIVE_CATEGORY_ORDER:
                pool = [nid for nid in negs_by_type.get(hn_type, ()) if nid != pos_id]
                if not pool:
                    continue
                neg_id = pool[pos_idx % len(pool)]
                tkey = (cid, pos_id, neg_id)
                if tkey in seen_triplet_keys:
                    continue
                seen_triplet_keys.add(tkey)
                triplet_id = opaque_id(
                    "trp",
                    {
                        "concept_id": cid,
                        "positive_sample_id": pos_id,
                        "negative_sample_id": neg_id,
                        "hard_negative_type": hn_type,
                        "split": "train",
                    },
                )
                mined_triplets.append(
                    TripletRecord(
                        triplet_id=triplet_id,
                        anchor_query=spec.canonical_fr,
                        concept_id=cid,
                        positive_sample_id=pos_id,
                        negative_sample_id=neg_id,
                        split="train",
                        hard_negative_type=hn_type,
                    )
                )

    if mnrl_batch_size > 1 and mined_triplets:
        packed_bs, leftover = _pack_conflict_free_batches(
            mined_triplets,
            mnrl_batch_size,
            sample_positive_concepts=sample_positive_concepts,
            sample_unknown_concepts=sample_unknown_concepts,
        )
        packed_flat = [t for b in packed_bs for t in b]
        verified_packed = validate_mnrl_batches(
            packed_flat,
            mnrl_batch_size,
            sample_positive_concepts=sample_positive_concepts,
            sample_unknown_concepts=sample_unknown_concepts,
            sample_negative_concepts=sample_negative_concepts,
            require_explicit_negative_verified=True,
        )
        ordered_triplets = tuple(packed_flat + leftover)
    else:
        verified_packed = []
        ordered_triplets = tuple(mined_triplets)

    verified_bs1 = validate_mnrl_batches(
        ordered_triplets,
        1,
        sample_positive_concepts=sample_positive_concepts,
        sample_unknown_concepts=sample_unknown_concepts,
        sample_negative_concepts=sample_negative_concepts,
        require_explicit_negative_verified=True,
    )

    packed_batches: dict[int, list[list[TripletRecord]]] = {1: verified_bs1}
    if mnrl_batch_size > 1:
        packed_batches[mnrl_batch_size] = verified_packed

    positive_pairs = {(t.concept_id, t.positive_sample_id) for t in ordered_triplets}
    easy_count = sum(1 for t in ordered_triplets if t.hard_negative_type == "easy_negative")
    hard_count = sum(
        1 for t in ordered_triplets if t.hard_negative_type.startswith("hard_negative")
    )

    return CuratedTripletPlan(
        triplets=ordered_triplets,
        packed_batches=MappingProxyType(packed_batches),
        positive_count=len(positive_pairs),
        easy_negative_count=easy_count,
        hard_negative_count=hard_count,
        recalibration_halted=recalibration_halted,
        halted_concepts=halted_concepts,
        unanimous_audit_error_rate=unanimous_audit_error_rate,
    )


__all__ = [
    "CuratedTripletPlan",
    "generate_mnrl_candidates",
]
