"""Lineage-preserving 7-axis source-aware splitting and FT1-GOLD exclusion firewall."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
import sqlite3
from types import MappingProxyType
from typing import Literal, Mapping

from eg2_research.contracts import (
    SPLIT_NAMES,
    DatasetBundle,
    RightsRecord,
    SampleRecord,
    SplitLeakageError,
    validate_group_disjoint_splits,
)
from gate0.identity import opaque_id
from gate0.split import relation_components
from gate1.canonical_json import sha256_digest

from dataset_workbench.dedup import hamming_distance_hex


@dataclass(frozen=True)
class SplitAssignment:
    """Deterministic 7-axis connected-component split assignment."""

    split_version: str
    split_by_sample_id: Mapping[str, str]
    component_by_sample_id: Mapping[str, str]
    dup_cluster_by_sample_id: Mapping[str, str]
    split_digest: str


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _check_gold_exclusion(
    asset_rows: list[dict[str, object]],
    *,
    gold_exclusion_bundle: DatasetBundle | None,
    gold_phash_by_sample_id: Mapping[str, str] | None,
    gold_phash_threshold: int,
) -> None:
    if gold_exclusion_bundle is None and not gold_phash_by_sample_id:
        return

    gold_sample_ids: set[str] = set()
    gold_shas: set[str] = set()
    gold_source_ids: set[str] = set()
    gold_performer_groups: set[str] = set()

    if gold_exclusion_bundle is not None:
        for gs in gold_exclusion_bundle.samples:
            gold_sample_ids.add(gs.sample_id)
            gold_shas.add(gs.source_revision_sha256)
            gold_source_ids.add(gs.source_id)
            gold_performer_groups.add(gs.performer_group_id)

    gold_phashes: list[tuple[str, str]] = []
    if gold_phash_by_sample_id:
        for g_sid, g_phash in gold_phash_by_sample_id.items():
            if isinstance(g_phash, str) and g_phash.strip():
                gold_phashes.append((str(g_sid), g_phash.strip().lower()))

    for rec in asset_rows:
        aid = str(rec["asset_id"])
        if aid in gold_sample_ids:
            raise SplitLeakageError(f"GOLD_EXCLUSION_OVERLAP:sample_id:{aid}")
        derived_from = rec["derived_from_asset_id"]
        if isinstance(derived_from, str) and derived_from in gold_sample_ids:
            raise SplitLeakageError(f"GOLD_EXCLUSION_OVERLAP:derived_from_asset_id:{aid}")

        for sha_field in ("original_sha256", "canonical_pixel_sha256", "source_revision_sha256"):
            sha_val = rec[sha_field]
            if isinstance(sha_val, str) and sha_val in gold_shas:
                raise SplitLeakageError(f"GOLD_EXCLUSION_OVERLAP:{sha_field}:{aid}")

        if str(rec["source_id"]) in gold_source_ids:
            raise SplitLeakageError(f"GOLD_EXCLUSION_OVERLAP:source_id:{aid}")

        if str(rec["performer_group_id"]) in gold_performer_groups:
            raise SplitLeakageError(f"GOLD_EXCLUSION_OVERLAP:performer_group_id:{aid}")

        asset_phash = rec["phash_hex"]
        if isinstance(asset_phash, str) and asset_phash and gold_phashes:
            for g_sid, g_phash in gold_phashes:
                if len(asset_phash) == len(g_phash):
                    dist = hamming_distance_hex(asset_phash, g_phash)
                    if dist <= gold_phash_threshold:
                        raise SplitLeakageError(
                            f"GOLD_EXCLUSION_OVERLAP:phash<=8:{aid}:gold={g_sid}:dist={dist}"
                        )


def _assign_three_split_components(
    components: list[tuple[str, tuple[str, ...], bool]],
    *,
    seed: str,
    allow_eval_only_train_fallback: bool = False,
) -> dict[str, str]:
    """Deterministically assign connected components to train/val/test preserving training rights."""
    if len(components) < 3:
        raise SplitLeakageError(
            f"INSUFFICIENT_COMPONENTS_FOR_THREE_SPLIT:{len(components)}<3"
        )

    def _order_key(item: tuple[str, tuple[str, ...], bool]) -> tuple[str, str]:
        comp_id, members, _ = item
        return (sha256_digest({"seed": seed, "component_id": comp_id}), members[0])

    train_ok = sorted([c for c in components if c[2]], key=_order_key)
    eval_only = sorted([c for c in components if not c[2]], key=_order_key)

    split_map: dict[str, str] = {}
    counts = {"train": 0, "val": 0, "test": 0}
    has_comp = {"train": False, "val": False, "test": False}

    def _place(comp: tuple[str, tuple[str, ...], bool], target: str) -> None:
        _, members, _ = comp
        counts[target] += len(members)
        has_comp[target] = True
        for aid in members:
            split_map[aid] = target

    if not train_ok:
        if not allow_eval_only_train_fallback:
            raise SplitLeakageError(
                "TRAINING_RIGHTS_REQUIRED_FOR_THREE_SPLIT: no assets with training_eligible=True"
            )
        # Structural fallback when explicitly permitted for exploratory non-training splits.
        ordered_all = sorted(components, key=_order_key)
        _place(ordered_all[0], "test")
        _place(ordered_all[1], "val")
        _place(ordered_all[2], "train")
        for comp in ordered_all[3:]:
            total = max(1, sum(counts.values()))
            deficits = {
                "train": 0.60 - counts["train"] / total,
                "val": 0.20 - counts["val"] / total,
                "test": 0.20 - counts["test"] / total,
            }
            target = max(deficits.items(), key=lambda kv: (kv[1], kv[0]))[0]
            _place(comp, target)
        return split_map

    # Place eval-only (non-training-eligible) components strictly in test/val.
    for comp in eval_only:
        if not has_comp["test"]:
            _place(comp, "test")
        elif not has_comp["val"]:
            _place(comp, "val")
        else:
            target = "val" if counts["val"] <= counts["test"] else "test"
            _place(comp, target)

    # Guarantee at least one component in train, val, and test using train_ok components.
    remaining_train_ok: list[tuple[str, tuple[str, ...], bool]] = []
    for comp in train_ok:
        if not has_comp["train"]:
            _place(comp, "train")
        elif not has_comp["test"]:
            _place(comp, "test")
        elif not has_comp["val"]:
            _place(comp, "val")
        else:
            remaining_train_ok.append(comp)

    for comp in remaining_train_ok:
        total = max(1, sum(counts.values()))
        deficits = {
            "train": 0.60 - counts["train"] / total,
            "val": 0.20 - counts["val"] / total,
            "test": 0.20 - counts["test"] / total,
        }
        target = max(deficits.items(), key=lambda kv: (kv[1], kv[0]))[0]
        _place(comp, target)

    return split_map


def compute_source_aware_split(
    db: sqlite3.Connection,
    *,
    split_mode: Literal["eval_only", "three_split"] = "eval_only",
    seed: str = "split_v1",
    gold_exclusion_bundle: DatasetBundle | None = None,
    gold_phash_by_sample_id: Mapping[str, str] | None = None,
    gold_phash_threshold: int = 8,
    eligible_only: bool = True,
    allow_eval_only_train_fallback: bool = False,
) -> SplitAssignment:
    """Compute a 7-axis leakage-disjoint split preserving all original lineage keys verbatim."""
    if split_mode not in ("eval_only", "three_split"):
        raise ValueError(f"INVALID_SPLIT_MODE:{split_mode!r}")
    if not isinstance(seed, str) or not seed.strip():
        raise ValueError("seed must be a non-empty string")
    if isinstance(gold_phash_threshold, bool) or gold_phash_threshold < 0:
        raise ValueError("gold_phash_threshold must be a non-negative integer")
    if not isinstance(allow_eval_only_train_fallback, bool):
        raise ValueError("allow_eval_only_train_fallback must be a bool")

    where_clause = "WHERE (r.eval_eligible = 1 OR r.training_eligible = 1)" if eligible_only else ""
    rows = db.execute(
        f"""
        SELECT a.asset_id, a.original_sha256, a.canonical_pixel_sha256,
               a.source_id, a.source_revision_sha256, a.group_id,
               a.performer_group_id, a.session_id, a.derived_from_asset_id,
               a.dup_cluster_id, a.phash_hex,
               COALESCE(r.eval_eligible, 0) AS eval_eligible,
               COALESCE(r.training_eligible, 0) AS training_eligible,
               COALESCE(r.third_party_ai_processing_eligible, 0) AS ai_eligible,
               COALESCE(r.minors_excluded, 0) AS minors_excluded,
               COALESCE(r.pii_redacted, 1) AS pii_redacted,
               COALESCE(r.derived_artifact_cleared, 0) AS derived_artifact_cleared,
               COALESCE(r.license_or_grant_ref, 'owner_manual_catalogue_unverified') AS license_ref,
               r.retention_deletion_ref
        FROM assets a
        LEFT JOIN asset_rights r ON a.asset_id = r.asset_id
        {where_clause}
        ORDER BY a.asset_id ASC
        """
    ).fetchall()

    if not rows:
        raise ValueError("NO_ELIGIBLE_ASSETS_FOR_SPLIT")

    asset_rows: list[dict[str, object]] = []
    sample_records: list[SampleRecord] = []
    dup_cluster_by_sample: dict[str, str] = {}
    training_ok_by_asset: dict[str, bool] = {}

    for row in rows:
        (
            asset_id,
            orig_sha,
            pix_sha,
            source_id,
            rev_sha,
            group_id,
            perf_group_id,
            sess_id,
            derived_from,
            dup_cluster_id,
            phash_hex,
            eval_ok,
            train_ok,
            ai_ok,
            minors_ok,
            pii_ok,
            derived_ok,
            license_ref,
            retention_ref,
        ) = row
        aid = str(asset_id)
        dup_str = str(dup_cluster_id) if dup_cluster_id else None
        if dup_str:
            dup_cluster_by_sample[aid] = dup_str

        is_train_ok = bool(train_ok and minors_ok and derived_ok and retention_ref)
        training_ok_by_asset[aid] = is_train_ok

        asset_rows.append(
            {
                "asset_id": aid,
                "original_sha256": str(orig_sha),
                "canonical_pixel_sha256": str(pix_sha) if pix_sha else None,
                "source_id": str(source_id),
                "source_revision_sha256": str(rev_sha),
                "group_id": str(group_id),
                "performer_group_id": str(perf_group_id),
                "session_id": str(sess_id),
                "derived_from_asset_id": str(derived_from) if derived_from else None,
                "dup_cluster_id": dup_str,
                "phash_hex": str(phash_hex) if phash_hex else None,
            }
        )
        rights = RightsRecord(
            rights_cleared=bool(eval_ok or train_ok),
            training_cleared=bool(train_ok),
            cloud_transfer_cleared=bool(ai_ok),
            minors_excluded=bool(minors_ok),
            license_or_grant_ref=str(license_ref),
            pii_redacted=bool(pii_ok),
            derived_artifact_cleared=bool(derived_ok),
            retention_deletion_ref=str(retention_ref) if retention_ref else None,
        )
        sample_records.append(
            SampleRecord(
                sample_id=aid,
                source_id=str(source_id),
                source_revision_sha256=str(rev_sha),
                group_id=str(group_id),
                performer_group_id=str(perf_group_id),
                session_id=str(sess_id),
                derived_from_asset_id=str(derived_from) if derived_from else None,
                modality="image",
                temporal=None,
                rights=rights,
                synthetic_only=True,
            )
        )

    _check_gold_exclusion(
        asset_rows,
        gold_exclusion_bundle=gold_exclusion_bundle,
        gold_phash_by_sample_id=gold_phash_by_sample_id,
        gold_phash_threshold=gold_phash_threshold,
    )

    asset_ids = [str(r["asset_id"]) for r in asset_rows]
    seen_ids = set(asset_ids)
    by_source_id: dict[str, list[str]] = defaultdict(list)
    by_rev_sha: dict[str, list[str]] = defaultdict(list)
    by_orig_sha: dict[str, list[str]] = defaultdict(list)
    by_group_id: dict[str, list[str]] = defaultdict(list)
    by_performer_group: dict[str, list[str]] = defaultdict(list)
    by_session_id: dict[str, list[str]] = defaultdict(list)
    by_derived_from: dict[str, list[str]] = defaultdict(list)
    by_dup_cluster: dict[str, list[str]] = defaultdict(list)

    for rec in asset_rows:
        aid = str(rec["asset_id"])
        by_source_id[str(rec["source_id"])].append(aid)
        by_rev_sha[str(rec["source_revision_sha256"])].append(aid)
        by_orig_sha[str(rec["original_sha256"])].append(aid)
        by_group_id[str(rec["group_id"])].append(aid)
        by_performer_group[str(rec["performer_group_id"])].append(aid)
        by_session_id[str(rec["session_id"])].append(aid)
        if rec["derived_from_asset_id"] is not None:
            by_derived_from[str(rec["derived_from_asset_id"])].append(aid)
        if rec["dup_cluster_id"] is not None:
            by_dup_cluster[str(rec["dup_cluster_id"])].append(aid)

    edges: list[tuple[str, str]] = []
    for bucket in (
        by_source_id,
        by_rev_sha,
        by_orig_sha,
        by_group_id,
        by_performer_group,
        by_session_id,
        by_derived_from,
        by_dup_cluster,
    ):
        for members in bucket.values():
            if len(members) > 1:
                head = members[0]
                for other in members[1:]:
                    edges.append((head, other))

    for rec in asset_rows:
        parent_ref = rec["derived_from_asset_id"]
        if not isinstance(parent_ref, str):
            continue
        aid = str(rec["asset_id"])
        if parent_ref in seen_ids:
            edges.append((aid, parent_ref))
        for src_match in by_source_id.get(parent_ref, ()):
            edges.append((aid, src_match))

    raw_components = relation_components(asset_ids, edges)
    component_by_sample: dict[str, str] = {}
    annotated_components: list[tuple[str, tuple[str, ...], bool]] = []
    for comp in raw_components:
        sorted_members = tuple(sorted(comp))
        comp_id = opaque_id("cmp", {"members": list(sorted_members)})
        comp_train_ok = all(training_ok_by_asset[aid] for aid in sorted_members)
        annotated_components.append((comp_id, sorted_members, comp_train_ok))
        for aid in sorted_members:
            component_by_sample[aid] = comp_id

    if split_mode == "eval_only":
        split_by_sample = {aid: "test" for aid in asset_ids}
        required_splits = frozenset({"test"})
    else:
        split_by_sample = _assign_three_split_components(
            annotated_components,
            seed=seed,
            allow_eval_only_train_fallback=allow_eval_only_train_fallback,
        )
        required_splits = SPLIT_NAMES

    validated_splits = validate_group_disjoint_splits(
        sample_records,
        split_by_sample,
        required_splits=required_splits,
        extra_group_axes={"dup_cluster_id": dup_cluster_by_sample},
    )

    split_digest = sha256_digest(
        {
            "split_by_sample_id": {
                str(k): str(v) for k, v in sorted(validated_splits.items())
            }
        }
    )
    split_version = f"split_{split_mode}_{split_digest[:12]}"
    created_at = _utc_now_iso()

    savepoint_name = "wb_dataset_split"
    outer_tx = db.in_transaction
    db.execute(f"SAVEPOINT {savepoint_name}")
    try:
        db.execute("DELETE FROM dataset_splits WHERE split_version = ?", (split_version,))
        db.executemany(
            """
            INSERT INTO dataset_splits (
                split_version, asset_id, split_name, component_id,
                dup_cluster_id, split_digest, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    split_version,
                    aid,
                    validated_splits[aid],
                    component_by_sample[aid],
                    dup_cluster_by_sample.get(aid),
                    split_digest,
                    created_at,
                )
                for aid in asset_ids
            ],
        )
        db.execute(f"RELEASE SAVEPOINT {savepoint_name}")
        if not outer_tx:
            db.commit()
    except Exception:
        db.execute(f"ROLLBACK TO SAVEPOINT {savepoint_name}")
        db.execute(f"RELEASE SAVEPOINT {savepoint_name}")
        raise

    return SplitAssignment(
        split_version=split_version,
        split_by_sample_id=MappingProxyType(dict(sorted(validated_splits.items()))),
        component_by_sample_id=MappingProxyType(dict(sorted(component_by_sample.items()))),
        dup_cluster_by_sample_id=MappingProxyType(dict(sorted(dup_cluster_by_sample.items()))),
        split_digest=split_digest,
    )


__all__ = [
    "SplitAssignment",
    "compute_source_aware_split",
]
