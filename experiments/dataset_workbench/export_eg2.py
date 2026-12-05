"""EG2-compatible DatasetBundle exporter & validation preview (FT1-SILVER firewall)."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
from types import MappingProxyType
from typing import Any, Literal, Mapping

from eg2_research.contracts import (
    SPLIT_NAMES,
    ConceptSpec,
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    RightsRecord,
    SampleRecord,
    SplitLeakageError,
    TripletRecord,
    validate_dataset_bundle,
    validate_group_disjoint_splits,
)
from gate0.identity import opaque_id
from gate0.split import relation_components
from gate1.canonical_json import sha256_digest

from dataset_workbench.profiles import DomainProfile, load_domain_profile

_SAFE_BUNDLE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$", re.ASCII)

_VOTE_TO_RELEVANCE: dict[str, tuple[str, int | None]] = {
    "present_strict": ("STRICT", 3),
    "present_broad_only": ("BROAD_ONLY", 1),
    "absent": ("IRRELEVANT", 0),
    "uncertain": ("UNKNOWN", None),
    "not_visible_occluded": ("UNKNOWN", None),
    "not_observed": ("UNJUDGED", None),
}
_RELEVANCE_TO_GRADE: dict[str, int | None] = {
    "STRICT": 3,
    "BROAD_ONLY": 1,
    "IRRELEVANT": 0,
    "UNKNOWN": None,
    "UNJUDGED": None,
}


@dataclass(frozen=True)
class ExportPreview:
    """Validation receipt and digests for an exported FT1-SILVER DatasetBundle."""

    bundle_id: str
    bundle_path: str
    validation_valid: bool
    human_gold_accepted: bool
    dataset_digest: str
    split_digest: str
    split_counts: Mapping[str, int]
    errors: tuple[str, ...]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_safe(value: Any) -> Any:
    if isinstance(value, Fraction):
        return f"{value.numerator}/{value.denominator}"
    if isinstance(value, tuple):
        return [_json_safe(item) for item in value]
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, Mapping):
        return {str(k): _json_safe(v) for k, v in sorted(value.items())}
    if hasattr(value, "__dataclass_fields__"):
        return _json_safe(asdict(value))
    return value


def serialize_domain_profile(profile: DomainProfile) -> str:
    """Serialize a DomainProfile to canonical JSON suitable for domain_profiles persistence."""
    payload = {
        "profile_id": profile.profile_id,
        "profile_version": profile.profile_version,
        "profile_sha256": profile.profile_sha256,
        "concepts": [
            {
                "concept_id": c.concept_id,
                "canonical_fr": c.canonical_fr,
                "family": c.family,
                "en_description": c.en_description,
                "tr_aliases": list(c.tr_aliases),
                "required_visible_evidence": c.required_visible_evidence,
                "hard_negatives": list(c.hard_negatives),
                "experiment_scope": profile.concept_scopes.get(c.concept_id, "FT1_STATIC_IMAGE"),
                "still_frame_sufficient": bool(
                    profile.still_frame_sufficient_by_concept.get(c.concept_id, False)
                ),
            }
            for c in profile.concepts
        ],
        "anatomical_cue_schema": {
            str(k): list(v) if isinstance(v, (list, tuple)) else v
            for k, v in profile.anatomical_cue_schema.items()
        },
        "rule_definitions": [dict(r) for r in profile.rule_definitions],
    }
    return json.dumps(payload, sort_keys=True, ensure_ascii=False)


def load_workspace_profile(db: sqlite3.Connection) -> DomainProfile:
    """Load the initialized DomainProfile from workspace SQLite custody DB."""
    row = db.execute(
        """
        SELECT profile_id, profile_version, profile_sha256, profile_json
        FROM domain_profiles
        ORDER BY created_at DESC, rowid DESC
        LIMIT 1
        """
    ).fetchone()
    if row is None:
        raise ValueError("WORKSPACE_PROFILE_NOT_INITIALIZED: run 'init' first")

    profile_id, profile_version, profile_sha256, profile_json = row
    if str(profile_id) == "ballet_v2":
        profile = load_domain_profile("ballet_v2")
        if profile.profile_sha256 == str(profile_sha256):
            return profile

    data = json.loads(str(profile_json))
    concepts: list[ConceptSpec] = []
    scopes: dict[str, str] = {}
    still_flags: dict[str, bool] = {}
    for item in data["concepts"]:
        cid = str(item["concept_id"])
        concepts.append(
            ConceptSpec(
                concept_id=cid,
                canonical_fr=str(item["canonical_fr"]),
                family=item["family"],
                en_description=str(item["en_description"]),
                tr_aliases=tuple(str(x) for x in item.get("tr_aliases", ())),
                required_visible_evidence=str(item["required_visible_evidence"]),
                hard_negatives=tuple(str(x) for x in item.get("hard_negatives", ())),
            )
        )
        scopes[cid] = str(item.get("experiment_scope", "FT1_STATIC_IMAGE"))
        still_flags[cid] = bool(item.get("still_frame_sufficient", True))

    return DomainProfile(
        profile_id=str(profile_id),
        profile_version=str(profile_version),
        profile_sha256=str(profile_sha256),
        concepts=tuple(concepts),
        concept_scopes=MappingProxyType(scopes),
        anatomical_cue_schema=MappingProxyType(dict(data.get("anatomical_cue_schema", {}))),
        rule_definitions=tuple(MappingProxyType(dict(r)) for r in data.get("rule_definitions", ())),
        still_frame_sufficient_by_concept=MappingProxyType(still_flags),
    )


def _modal_vote(votes: list[str]) -> str:
    counts = Counter(votes)
    if not counts:
        return "not_observed"
    ranked = counts.most_common()
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return "uncertain"
    return ranked[0][0]


def _compute_three_split(
    samples: list[SampleRecord],
    dup_clusters: Mapping[str, str | None],
) -> dict[str, str]:
    sample_ids = [s.sample_id for s in samples]
    by_axis: list[dict[str, list[str]]] = [defaultdict(list) for _ in range(7)]
    seen = set(sample_ids)
    by_source: dict[str, list[str]] = by_axis[0]

    for s in samples:
        by_axis[0][s.source_id].append(s.sample_id)
        by_axis[1][s.source_revision_sha256].append(s.sample_id)
        by_axis[2][s.group_id].append(s.sample_id)
        by_axis[3][s.performer_group_id].append(s.sample_id)
        by_axis[4][s.session_id].append(s.sample_id)
        if s.derived_from_asset_id is not None:
            by_axis[5][s.derived_from_asset_id].append(s.sample_id)
        d_cid = dup_clusters.get(s.sample_id)
        if d_cid:
            by_axis[6][d_cid].append(s.sample_id)

    edges: list[tuple[str, str]] = []
    for bucket in by_axis:
        for members in bucket.values():
            if len(members) > 1:
                head = members[0]
                for other in members[1:]:
                    edges.append((head, other))
    for s in samples:
        if s.derived_from_asset_id is not None:
            if s.derived_from_asset_id in seen:
                edges.append((s.sample_id, s.derived_from_asset_id))
            for src_match in by_source.get(s.derived_from_asset_id, ()):
                edges.append((s.sample_id, src_match))

    components = sorted(
        relation_components(sample_ids, edges),
        key=lambda comp: (-len(comp), comp[0]),
    )
    split_map: dict[str, str] = {}
    if len(components) < 3:
        cycle = ("train", "val", "test")
        for idx, comp in enumerate(components):
            target = cycle[idx % len(cycle)]
            for sid in comp:
                split_map[sid] = target
        return split_map

    # Reserve at least 1 component each for test, val, train, then fill ~60/20/20 by sample count.
    counts = {"train": 0, "val": 0, "test": 0}
    ordered_targets = ("test", "val", "train")
    for idx, comp in enumerate(components):
        if idx < 3:
            target = ordered_targets[idx]
        else:
            # Assign remaining components to keep ratios near 0.60 train / 0.20 val / 0.20 test.
            total_assigned = max(1, sum(counts.values()))
            deficits = {
                "train": 0.60 - counts["train"] / total_assigned,
                "val": 0.20 - counts["val"] / total_assigned,
                "test": 0.20 - counts["test"] / total_assigned,
            }
            target = max(deficits.items(), key=lambda item: (item[1], item[0]))[0]
        counts[target] += len(comp)
        for sid in comp:
            split_map[sid] = target
    return split_map


def _validate_bundle_with_required_splits(
    bundle: DatasetBundle,
    *,
    required_splits: frozenset[str],
) -> tuple[bool, str, str, dict[str, int], tuple[str, ...]]:
    if required_splits == SPLIT_NAMES:
        report = validate_dataset_bundle(bundle, require_training_rights=False)
        return (
            report.valid,
            report.dataset_digest,
            report.split_digest,
            dict(report.split_counts),
            report.errors,
        )

    errors: list[str] = []
    if bundle.human_gold_accepted:
        errors.append("SILVER_HUMAN_GOLD_FORBIDDEN")

    samples_by_id = {s.sample_id: s for s in bundle.samples}
    try:
        validated_splits = validate_group_disjoint_splits(
            bundle.samples,
            bundle.split_by_sample_id,
            required_splits=required_splits,
        )
    except (SplitLeakageError, ValueError) as exc:
        errors.append(str(exc))
        validated_splits = {
            s.sample_id: bundle.split_by_sample_id.get(s.sample_id, "")
            for s in bundle.samples
        }

    queries_by_id = {q.query_id: q for q in bundle.queries}
    seen_pairs: set[tuple[str, str]] = set()
    for j in bundle.judgments:
        pair = (j.query_id, j.sample_id)
        if pair in seen_pairs:
            errors.append(f"DUPLICATE_JUDGMENT_PAIR:{j.query_id}:{j.sample_id}")
        seen_pairs.add(pair)
        if j.query_id not in queries_by_id:
            errors.append(f"JUDGMENT_UNKNOWN_QUERY:{j.query_id}")
        if j.sample_id not in samples_by_id:
            errors.append(f"JUDGMENT_UNKNOWN_SAMPLE:{j.sample_id}")
        if bundle.synthetic_only and not j.synthetic_only:
            errors.append(f"NON_SYNTHETIC_JUDGMENT_IN_SYNTHETIC_BUNDLE:{j.query_id}:{j.sample_id}")

    split_counts = {
        name: sum(1 for s in bundle.samples if validated_splits.get(s.sample_id) == name)
        for name in sorted(SPLIT_NAMES)
    }
    dataset_digest = sha256_digest(
        {
            "bundle_id": bundle.bundle_id,
            "samples": _json_safe(bundle.samples),
            "concepts": _json_safe(bundle.concepts),
            "queries": _json_safe(bundle.queries),
            "judgments": _json_safe(bundle.judgments),
            "triplets": _json_safe(bundle.triplets),
            "split_by_sample_id": {
                str(k): str(v) for k, v in sorted(bundle.split_by_sample_id.items())
            },
            "synthetic_only": bundle.synthetic_only,
            "human_gold_accepted": bundle.human_gold_accepted,
        }
    )
    split_digest = sha256_digest(
        {
            "split_by_sample_id": {
                str(k): str(v) for k, v in sorted(bundle.split_by_sample_id.items())
            }
        }
    )
    return len(errors) == 0, dataset_digest, split_digest, split_counts, tuple(errors)


def export_silver_bundle(
    db: sqlite3.Connection,
    workspace_dir: Path,
    profile: DomainProfile,
    *,
    bundle_id: str,
    split_mode: Literal["eval_only", "three_split"] = "eval_only",
    synthetic_only: bool = False,
) -> ExportPreview:
    """Export an FT1-SILVER DatasetBundle JSON & manifest with human_gold_accepted=False."""
    if not isinstance(bundle_id, str) or not _SAFE_BUNDLE_ID_RE.fullmatch(bundle_id):
        raise ValueError(f"INVALID_BUNDLE_ID:{bundle_id!r}")
    if split_mode not in ("eval_only", "three_split"):
        raise ValueError(f"INVALID_SPLIT_MODE:{split_mode!r}")
    if not isinstance(synthetic_only, bool):
        raise ValueError("synthetic_only must be a bool")

    rows = db.execute(
        """
        SELECT a.asset_id, a.source_id, a.source_revision_sha256,
               a.group_id, a.performer_group_id, a.session_id,
               a.derived_from_asset_id, a.dup_cluster_id,
               r.eval_eligible, r.training_eligible,
               r.third_party_ai_processing_eligible, r.minors_excluded,
               r.pii_redacted, r.derived_artifact_cleared,
               r.license_or_grant_ref, r.retention_deletion_ref
        FROM assets a
        JOIN asset_rights r ON a.asset_id = r.asset_id
        WHERE r.eval_eligible = 1 OR r.training_eligible = 1
        ORDER BY a.asset_id ASC
        """
    ).fetchall()
    if not rows:
        raise ValueError("NO_ELIGIBLE_ASSETS_FOR_EXPORT")

    samples: list[SampleRecord] = []
    dup_clusters: dict[str, str | None] = {}
    for row in rows:
        (
            asset_id,
            source_id,
            rev_sha,
            group_id,
            perf_group_id,
            sess_id,
            derived_from,
            dup_cluster_id,
            eval_ok,
            train_ok,
            ai_ok,
            minors_ok,
            pii_ok,
            derived_ok,
            license_ref,
            retention_ref,
        ) = row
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
        samples.append(
            SampleRecord(
                sample_id=str(asset_id),
                source_id=str(source_id),
                source_revision_sha256=str(rev_sha),
                group_id=str(group_id),
                performer_group_id=str(perf_group_id),
                session_id=str(sess_id),
                derived_from_asset_id=str(derived_from) if derived_from else None,
                modality="image",
                temporal=None,
                rights=rights,
                synthetic_only=synthetic_only,
            )
        )
        dup_clusters[str(asset_id)] = str(dup_cluster_id) if dup_cluster_id else None

    if split_mode == "eval_only":
        split_by_sample_id = {s.sample_id: "test" for s in samples}
        required_splits = frozenset({"test"})
    else:
        split_by_sample_id = _compute_three_split(samples, dup_clusters)
        required_splits = SPLIT_NAMES

    # Collect human adjudications (latest per asset_id, concept_id)
    human_adj_by_pair: dict[tuple[str, str], dict[str, str]] = {}
    adj_rows = db.execute(
        """
        SELECT adjudication_id, asset_id, concept_id, relevance_state, reviewer_id
        FROM human_adjudications
        ORDER BY created_at ASC, rowid ASC
        """
    ).fetchall()
    observed_concepts: set[str] = set()
    for adj_id, asset_id, concept_id, rel_state, reviewer_id in adj_rows:
        human_adj_by_pair[(str(asset_id), str(concept_id))] = {
            "adjudication_id": str(adj_id),
            "relevance_state": str(rel_state),
            "reviewer_id": str(reviewer_id),
        }
        observed_concepts.add(str(concept_id))

    # Collect committed AI observations grouped by (asset_id, concept_id) -> provider_family -> votes
    ai_votes_by_pair: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(
        lambda: defaultdict(list)
    )
    obs_rows = db.execute(
        """
        SELECT o.asset_id, s.provider_family, o.concepts_json
        FROM ai_tile_observations o
        JOIN ai_review_sessions s ON o.session_id = s.session_id
        WHERE o.status = 'COMMITTED'
        ORDER BY s.created_at ASC, o.rowid ASC
        """
    ).fetchall()
    for asset_id, provider_family, concepts_json in obs_rows:
        parsed_concepts = json.loads(str(concepts_json))
        if not isinstance(parsed_concepts, Mapping):
            continue
        for cid, vote in parsed_concepts.items():
            cid_str = str(cid)
            ai_votes_by_pair[(str(asset_id), cid_str)][str(provider_family)].append(str(vote))
            observed_concepts.add(cid_str)

    still_concepts = profile.still_frame_concepts()
    active_concept_ids = [cid for cid in still_concepts if cid in observed_concepts]
    if not active_concept_ids:
        static_only = profile.still_frame_concepts("FT1_STATIC_IMAGE")
        active_concept_ids = list(static_only[:1] if static_only else still_concepts[:1])

    queries: list[QuerySpec] = []
    judgments: list[JudgmentRecord] = []
    for cid in active_concept_ids:
        concept = profile.concept_by_id(cid)
        query_id = opaque_id(
            "qry",
            {"profile_id": profile.profile_id, "concept_id": cid},
        )
        q_judgments: list[JudgmentRecord] = []
        for sample in samples:
            pair_key = (sample.sample_id, cid)
            adj = human_adj_by_pair.get(pair_key)
            if adj is not None:
                rel_state = adj["relevance_state"]
                grade = _RELEVANCE_TO_GRADE[rel_state]
                reviewer_id = adj["reviewer_id"]
                adjudication_ref: str | None = adj["adjudication_id"]
                uncertainty: str | None = None if rel_state not in ("UNKNOWN", "UNJUDGED") else "HUMAN_ABSTAINED"
                is_human = True
            else:
                fam_votes = ai_votes_by_pair.get(pair_key, {})
                family_modals = {fam: _modal_vote(votes) for fam, votes in fam_votes.items() if votes}
                reviewer_id = "ai_silver_consensus"
                adjudication_ref = None
                is_human = False
                if len(family_modals) >= 2 and len(set(family_modals.values())) == 1:
                    consensus_vote = next(iter(family_modals.values()))
                    rel_state, grade = _VOTE_TO_RELEVANCE.get(consensus_vote, ("UNKNOWN", None))
                    uncertainty = None if rel_state not in ("UNKNOWN", "UNJUDGED") else consensus_vote
                elif family_modals:
                    rel_state = "UNKNOWN"
                    grade = None
                    uncertainty = (
                        "SINGLE_FAMILY_ONLY"
                        if len(family_modals) == 1
                        else "CROSS_FAMILY_DISAGREEMENT"
                    )
                else:
                    rel_state = "UNJUDGED"
                    grade = None
                    uncertainty = "NOT_OBSERVED"

            if synthetic_only:
                evidence_class = "EDITORIAL_INFERENCE"
                evidence_status = "SYNTHETIC_FIXTURE"
            else:
                evidence_class = "VISUALLY_OBSERVED" if is_human else "EDITORIAL_INFERENCE"
                evidence_status = (
                    "NOT_OBSERVED" if rel_state in ("UNKNOWN", "UNJUDGED") else "OBSERVED"
                )

            jrec = JudgmentRecord(
                query_id=query_id,
                sample_id=sample.sample_id,
                reviewer_id=reviewer_id,
                relevance_state=rel_state,
                grade=grade,
                evidence_class=evidence_class,
                evidence_status=evidence_status,
                rubric_version="v1",
                synthetic_only=synthetic_only,
                uncertainty=uncertainty,
                adjudication_ref=adjudication_ref,
            )
            q_judgments.append(jrec)
            judgments.append(jrec)

        judged_complete = all(
            j.relevance_state in ("STRICT", "BROAD_ONLY", "IRRELEVANT") for j in q_judgments
        )
        has_positive = any(
            j.relevance_state in ("STRICT", "BROAD_ONLY") for j in q_judgments
        )
        queries.append(
            QuerySpec(
                query_id=query_id,
                text=concept.canonical_fr,
                language="FR",
                concept_id=cid,
                modality="image",
                judged_pool_complete=judged_complete,
                has_positive=has_positive,
            )
        )

    export_concepts = tuple(profile.concept_by_id(cid) for cid in still_concepts)
    triplets: tuple[TripletRecord, ...] = ()

    # Epistemic firewall: ALWAYS False for FT1-SILVER exports.
    human_gold_accepted = False
    bundle = DatasetBundle(
        bundle_id=bundle_id,
        samples=tuple(samples),
        concepts=export_concepts,
        queries=tuple(queries),
        judgments=tuple(judgments),
        triplets=triplets,
        split_by_sample_id=split_by_sample_id,
        synthetic_only=synthetic_only,
        human_gold_accepted=human_gold_accepted,
    )

    valid, dataset_digest, split_digest, split_counts, errors = _validate_bundle_with_required_splits(
        bundle,
        required_splits=required_splits,
    )

    ws = Path(workspace_dir)
    bundle_relpath = Path("exports/eg2_bundles") / f"{bundle_id}.json"
    bundle_abs = ws / bundle_relpath
    bundle_abs.parent.mkdir(parents=True, exist_ok=True)

    bundle_doc = {
        "bundle_id": bundle.bundle_id,
        "dataset_tier": "SILVER_EXPLORATORY",
        "profile_id": profile.profile_id,
        "profile_version": profile.profile_version,
        "profile_sha256": profile.profile_sha256,
        "split_mode": split_mode,
        "synthetic_only": bundle.synthetic_only,
        "human_gold_accepted": False,
        "validation_valid": valid,
        "dataset_digest": dataset_digest,
        "split_digest": split_digest,
        "split_counts": split_counts,
        "errors": list(errors),
        "samples": _json_safe(bundle.samples),
        "concepts": _json_safe(bundle.concepts),
        "queries": _json_safe(bundle.queries),
        "judgments": _json_safe(bundle.judgments),
        "triplets": _json_safe(bundle.triplets),
        "split_by_sample_id": {
            str(k): str(v) for k, v in sorted(bundle.split_by_sample_id.items())
        },
    }

    fd, tmp_name = tempfile.mkstemp(prefix=".wb_bundle_", dir=str(bundle_abs.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        tmp_path.write_text(
            json.dumps(bundle_doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        os.replace(tmp_path, bundle_abs)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    created_at = _utc_now_iso()
    with db:
        db.execute(
            """
            INSERT INTO dataset_manifests (
                bundle_id, bundle_relpath, dataset_digest, split_digest,
                human_gold_accepted, synthetic_only, validation_valid, created_at
            ) VALUES (?, ?, ?, ?, 0, ?, ?, ?)
            ON CONFLICT(bundle_id) DO UPDATE SET
                bundle_relpath = excluded.bundle_relpath,
                dataset_digest = excluded.dataset_digest,
                split_digest = excluded.split_digest,
                human_gold_accepted = 0,
                synthetic_only = excluded.synthetic_only,
                validation_valid = excluded.validation_valid,
                created_at = excluded.created_at
            """,
            (
                bundle_id,
                bundle_relpath.as_posix(),
                dataset_digest,
                split_digest,
                int(synthetic_only),
                int(valid),
                created_at,
            ),
        )

    return ExportPreview(
        bundle_id=bundle_id,
        bundle_path=bundle_relpath.as_posix(),
        validation_valid=valid,
        human_gold_accepted=False,
        dataset_digest=dataset_digest,
        split_digest=split_digest,
        split_counts=split_counts,
        errors=errors,
    )


__all__ = [
    "ExportPreview",
    "export_silver_bundle",
    "load_workspace_profile",
    "serialize_domain_profile",
]
