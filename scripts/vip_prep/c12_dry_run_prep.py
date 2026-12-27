"""Non-invasive C12 / C21-C24 synthetic small-gallery & answerability dry-run prep.

Exercises frozen C21 scorer contracts (`run_study`, `recompute_metrics`,
`pair_result_from_personal_local_library_search`, `pair_result_from_metadata_ranking`,
`freeze_study_labels`) over 28 synthetic intent slots and a 5-video synthetic gallery.

Boundaries:
- Pure synthetic fake fixtures only (zero real media, zero real models, zero MPS).
- `GOLD_ACCEPTED = False`, `human_gold_accepted = False`, `STUDY_EXECUTION = NOT_AUTHORIZED`.
- Does not modify `src/vip_fvs/retrieval_study_run.py`.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import secrets
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
for extra in (REPO_ROOT / "src", REPO_ROOT / "experiments"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from vip_fvs.personal_local_library_search import (  # noqa: E402
    PersonalLocalLibrarySearchHit,
    PersonalLocalLibrarySearchResult,
)
from vip_fvs.retrieval_study_adapter import (  # noqa: E402
    MetadataVideo,
    StudyLabels,
    StudyQuery,
    _compute_ordinal_agreement,
    freeze_study_labels,
    recompute_metrics,
)
from vip_fvs.retrieval_study_run import (  # noqa: E402
    ArmSpec,
    StudyRunSpec,
    pair_result_from_metadata_ranking,
    pair_result_from_personal_local_library_search,
    run_study,
)


SYNTHETIC_GALLERY_SIZE = 5
PUBLIC_ALLOWLIST_KEYS = frozenset({
    "judge_id",
    "query_id",
    "query",
    "kind",
    "video_label",
    "moment_label",
})
FORBIDDEN_PUBLIC_KEYS = frozenset({
    "arm_id",
    "rank",
    "score",
    "video_id",
    "source_occurrence_id",
    "source_revision_id",
    "locator",
    "start_pts",
    "end_pts_exclusive",
    "candidate_locators",
    "candidate_id",
})


def _fraction_json(val: Any) -> Any:
    if isinstance(val, Fraction):
        return {"numerator": val.numerator, "denominator": val.denominator, "float": float(val)}
    if isinstance(val, dict) or hasattr(val, "items"):
        return {str(k): _fraction_json(v) for k, v in val.items()}
    if isinstance(val, (tuple, list)):
        return [_fraction_json(v) for v in val]
    return val


def _build_28_synthetic_slots() -> tuple[tuple[StudyQuery, ...], tuple[tuple[str, str], ...], dict[str, str]]:
    """Construct 28 synthetic C12 intent slots across CTX, MOV, PAR, AMB, NEG."""
    specs = [
        # CTX (6)
        ("C12-Q01", "CTX", "ANSWERABLE", "synthetic studio warm lighting floor", False),
        ("C12-Q02", "CTX", "ANSWERABLE", "synthetic stage blue backdrop solo", False),
        ("C12-Q03", "CTX", "ANSWERABLE", "synthetic wooden rehearsal barre corner", False),
        ("C12-Q04", "CTX", "ANSWERABLE", "synthetic curtain wings spot light", False),
        ("C12-Q05", "CTX", "ANSWERABLE", "synthetic mirror wall group formation", False),
        ("C12-Q06", "CTX", "ANSWERABLE", "synthetic prop chair center stage", False),
        # MOV (7)
        ("C12-Q07", "MOV", "ANSWERABLE", "synthetic pirouette turn sequence", False),
        ("C12-Q08", "MOV", "ANSWERABLE", "synthetic grand jete leap across floor", False),
        ("C12-Q09", "MOV", "ANSWERABLE", "synthetic slow arabesque extension", False),
        ("C12-Q10", "MOV", "ANSWERABLE", "synthetic floorwork spiral recovery", False),
        ("C12-Q11", "MOV", "ANSWERABLE", "synthetic ensemble synchronized entrance", False),
        ("C12-Q12", "MOV", "ANSWERABLE", "synthetic partner lift overhead hold", False),
        ("C12-Q13", "MOV", "ANSWERABLE", "synthetic rapid footwork petit allegro", False),
        # PAR (5) - paraphrased vocabulary absent from MetadataVideo titles/tags
        ("C12-Q14", "PAR", "ANSWERABLE", "performer spinning swiftly on one toe", False),
        ("C12-Q15", "PAR", "ANSWERABLE", "dancer airborne gliding sideways", False),
        ("C12-Q16", "PAR", "ANSWERABLE", "low seated crouch transitioning upward", False),
        ("C12-Q17", "PAR", "ANSWERABLE", "two figures moving in mirrored symmetry", False),
        ("C12-Q18", "PAR", "ANSWERABLE", "still pose held before dim curtain", False),
        # AMB (5) - 4 ANSWERABLE + 1 UNKNOWN_OR_NOT_EVALUABLE
        ("C12-Q19", "AMB", "ANSWERABLE", "solo rehearsal turn without music", False),
        ("C12-Q20", "AMB", "ANSWERABLE", "duo slow balance near stage edge", False),
        ("C12-Q21", "AMB", "ANSWERABLE", "performance lighting costume change", False),
        ("C12-Q22", "AMB", "ANSWERABLE", "ensemble pause before final bow", False),
        ("C12-Q23", "AMB", "UNKNOWN_OR_NOT_EVALUABLE", "occluded background silhouette step", False),
        # NEG (5) - CONFIRMED_NO_MATCH
        ("C12-Q24", "NEG", "CONFIRMED_NO_MATCH", "outdoor snowy alpine skiing trail", True),
        ("C12-Q25", "NEG", "CONFIRMED_NO_MATCH", "kitchen espresso machine steaming milk", True),
        ("C12-Q26", "NEG", "CONFIRMED_NO_MATCH", "synthetic underwater scuba diver reef", True),
        ("C12-Q27", "NEG", "CONFIRMED_NO_MATCH", "synthetic acrobatic trapeze net drop", True),
        ("C12-Q28", "NEG", "CONFIRMED_NO_MATCH", "synthetic tap shoes metal floor solo", True),
    ]
    queries = tuple(StudyQuery(qid, text, confirmed_no_match=no_match)
                    for qid, _cat, _ans, text, no_match in specs)
    answerability = tuple((qid, ans) for qid, _cat, ans, _text, _nm in specs)
    categories = {qid: cat for qid, cat, _ans, _text, _nm in specs}
    return queries, answerability, categories


def _synthetic_gallery(revision_suffix: str = "") -> tuple[tuple[MetadataVideo, ...], dict[str, str]]:
    """5-video synthetic gallery matching C11 minimum eligibility (|G| = 5)."""
    metadata = (
        MetadataVideo(
            "syn-vid-01", f"syn-rev-01{revision_suffix}",
            title="synthetic studio warm lighting floor",
            description="rehearsal barre corner pirouette turn sequence",
            tags=("studio", "pirouette", "floor"),
        ),
        MetadataVideo(
            "syn-vid-02", f"syn-rev-02{revision_suffix}",
            title="synthetic stage blue backdrop solo",
            description="arabesque extension curtain wings spot light",
            tags=("stage", "arabesque", "solo"),
        ),
        MetadataVideo(
            "syn-vid-03", f"syn-rev-03{revision_suffix}",
            title="synthetic mirror wall group formation",
            description="ensemble synchronized entrance grand jete leap",
            tags=("ensemble", "leap", "mirror"),
        ),
        MetadataVideo(
            "syn-vid-04", f"syn-rev-04{revision_suffix}",
            title="synthetic partner lift overhead hold",
            description="duo balance performance lighting costume",
            tags=("duo", "lift", "performance"),
        ),
        MetadataVideo(
            "syn-vid-05", f"syn-rev-05{revision_suffix}",
            title="synthetic prop chair center stage",
            description="floorwork spiral recovery rapid footwork",
            tags=("chair", "floorwork", "footwork"),
        ),
    )
    occ_to_video = {f"syn-occ-0{i}": f"syn-vid-0{i}" for i in range(1, 6)}
    return metadata, occ_to_video


def _make_b22_result(
    query: StudyQuery,
    *,
    snapshot_sha: str,
    compat_sha: str,
    video_ranks: list[tuple[int, float, int]],
    revision_suffix: str = "",
) -> PersonalLocalLibrarySearchResult:
    """Create synthetic B22 PersonalLocalLibrarySearchResult (video_idx 1..5, score, pts_base)."""
    hits = []
    for rank, (vid_idx, score, pts_base) in enumerate(video_ranks, start=1):
        hits.append(
            PersonalLocalLibrarySearchHit(
                rank=rank,
                score=score,
                generation_id=f"syn-gen-{vid_idx}",
                revision_id=f"syn-lib-rev-{vid_idx}",
                row_id=rank - 1,
                expected_ordinal=rank - 1,
                window_fingerprint=f"syn-wf-{query.query_id}-{rank}",
                occurrence_id=f"syn-occ-0{vid_idx}",
                source_revision_id=f"syn-rev-0{vid_idx}{revision_suffix}",
                source_sha256=f"{vid_idx}" * 64,
                stream_index=0,
                start_pts=pts_base,
                end_pts_exclusive=pts_base + 1500,
                timebase_num=1,
                timebase_den=1000,
                processor_receipt={"evidence_scope": "preflight", "retained_frame_count": 4},
                policy={"source_time_policy_id": "source-pts-v1"},
            )
        )
    return PersonalLocalLibrarySearchResult(
        query_id=f"lib-{query.query_id}",
        snapshot_sha256=snapshot_sha,
        query_sha256=hashlib.sha256(query.text.encode("utf-8")).hexdigest(),
        compatibility_sha256=compat_sha,
        hits=tuple(hits),
    )


def _build_pairs_for_query(
    q: StudyQuery,
    *,
    idx: int,
    spec: StudyRunSpec,
    snapshot_sha: str,
    compat_sha: str,
    target_video_by_query: dict[str, int],
    revision_suffix: str = "",
) -> list[Any]:
    metadata_videos, occ_to_video = _synthetic_gallery(revision_suffix=revision_suffix)
    pairs = []
    if q.query_id == "C12-Q23":
        sem_res = _make_b22_result(
            q, snapshot_sha=snapshot_sha, compat_sha=compat_sha,
            video_ranks=[(2, 0.42, 3000)], revision_suffix=revision_suffix,
        )
        pairs.append(pair_result_from_personal_local_library_search(
            sem_res, query_id=q.query_id, arm_id="semantic", spec=spec,
            video_id_by_occurrence=occ_to_video, expected_compatibility_sha256=compat_sha,
        ))
    elif q.confirmed_no_match:
        if q.query_id == "C12-Q28":
            sem_res = _make_b22_result(
                q, snapshot_sha=snapshot_sha, compat_sha=compat_sha,
                video_ranks=[(5, 0.51, 500)], revision_suffix=revision_suffix,
            )
            pairs.append(pair_result_from_personal_local_library_search(
                sem_res, query_id=q.query_id, arm_id="semantic", spec=spec,
                video_id_by_occurrence=occ_to_video, expected_compatibility_sha256=compat_sha,
            ))
        else:
            sem_empty = _make_b22_result(
                q, snapshot_sha=snapshot_sha, compat_sha=compat_sha,
                video_ranks=[], revision_suffix=revision_suffix,
            )
            pairs.append(pair_result_from_personal_local_library_search(
                sem_empty, query_id=q.query_id, arm_id="semantic", spec=spec,
                video_id_by_occurrence=occ_to_video, explicit_abstention=True,
            ))
    else:
        target = target_video_by_query[q.query_id]
        other_1 = (target % SYNTHETIC_GALLERY_SIZE) + 1
        other_2 = ((target + 1) % SYNTHETIC_GALLERY_SIZE) + 1
        ranks = [
            (target, 0.91 - (idx % 3) * 0.02, 1000),
            (target, 0.87 - (idx % 3) * 0.02, 2600),
            (other_1, 0.64, 500),
            (other_2, 0.52, 900),
        ]
        sem_res = _make_b22_result(
            q, snapshot_sha=snapshot_sha, compat_sha=compat_sha,
            video_ranks=ranks, revision_suffix=revision_suffix,
        )
        pairs.append(pair_result_from_personal_local_library_search(
            sem_res, query_id=q.query_id, arm_id="semantic", spec=spec,
            video_id_by_occurrence=occ_to_video, expected_compatibility_sha256=compat_sha,
        ))

    pairs.append(pair_result_from_metadata_ranking(
        metadata_videos, query_id=q.query_id, arm_id="metadata", spec=spec,
    ))
    pairs.append(pair_result_from_metadata_ranking(
        metadata_videos, query_id=q.query_id, arm_id="metadata_forced_top_k_sensitivity", spec=spec,
    ))
    return pairs


def _build_synthetic_labels(
    private_resolvers: tuple[Any, ...],
    target_video_by_query: dict[str, int],
) -> tuple[dict[str, dict[str, Any]], dict[str, tuple[dict[str, Any], dict[str, Any]]]]:
    adjudicated: dict[str, dict[str, Any]] = {}
    independent: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    for res_row in private_resolvers:
        jid = res_row["judge_id"]
        qid = res_row["query_id"]
        vid = res_row["video_id"]
        target_vid = (
            f"syn-vid-0{target_video_by_query[qid]}"
            if qid in target_video_by_query
            else None
        )
        if qid == "C12-Q23":
            adjudicated[jid] = (
                {"judgeability": "CANNOT_JUDGE", "usefulness": None}
                if res_row["kind"] == "video"
                else {"judgeability": "CANNOT_JUDGE", "useful": None, "moment_usefulness": None}
            )
            independent[jid] = (
                {"judgeability": "CANNOT_JUDGE", "usefulness": None},
                {"judgeability": "CANNOT_JUDGE", "usefulness": None},
            )
            continue

        if res_row["kind"] == "video":
            if target_vid is not None and vid == target_vid:
                adjudicated[jid] = {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"}
                j2 = "PARTLY_USEFUL" if int(qid[-2:]) % 5 == 0 else "USEFUL"
                independent[jid] = (
                    {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                    {"judgeability": "JUDGEABLE", "usefulness": j2},
                )
            elif qid == "C12-Q28":
                adjudicated[jid] = {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"}
                independent[jid] = (
                    {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
                    {"judgeability": "JUDGEABLE", "usefulness": "PARTLY_USEFUL"},
                )
            else:
                is_partly = int(vid[-1]) % 2 == 1 and target_vid is not None
                adj_label = "PARTLY_USEFUL" if is_partly else "NOT_USEFUL"
                disagree = (int(qid[-2:]) + int(vid[-1])) % 5 == 0
                j2_label = ("NOT_USEFUL" if is_partly else "PARTLY_USEFUL") if disagree else adj_label
                independent[jid] = (
                    {"judgeability": "JUDGEABLE", "usefulness": adj_label},
                    {"judgeability": "JUDGEABLE", "usefulness": j2_label},
                )
                adjudicated[jid] = {"judgeability": "JUDGEABLE", "usefulness": adj_label}
        else:
            if target_vid is not None and vid == target_vid:
                adjudicated[jid] = {
                    "judgeability": "JUDGEABLE",
                    "useful": True,
                    "moment_usefulness": "USEFUL",
                }
                j2 = "PARTLY_USEFUL" if int(qid[-2:]) % 4 == 0 else "USEFUL"
                independent[jid] = (
                    {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                    {"judgeability": "JUDGEABLE", "usefulness": j2},
                )
            else:
                adjudicated[jid] = {
                    "judgeability": "JUDGEABLE",
                    "useful": False,
                    "moment_usefulness": "NOT_USEFUL",
                }
                independent[jid] = (
                    {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
                    {
                        "judgeability": "JUDGEABLE",
                        "usefulness": "PARTLY_USEFUL" if int(qid[-2:]) % 3 == 0 else "NOT_USEFUL",
                    },
                )
    return adjudicated, independent


def _check_blind_bundles(public_judgments: tuple[Any, ...], run_seed: bytes, result_obj: Any) -> None:
    assert len(public_judgments) > 0
    for pub_row in public_judgments:
        keys = frozenset(pub_row.keys())
        assert keys == PUBLIC_ALLOWLIST_KEYS, f"Unexpected public keys: {keys}"
        assert keys.isdisjoint(FORBIDDEN_PUBLIC_KEYS)
        assert pub_row["video_label"] is None and pub_row["moment_label"] is None
    assert run_seed.hex() not in repr(result_obj)


def run_dry_run() -> dict[str, Any]:
    queries, answerability, categories = _build_28_synthetic_slots()
    snapshot_sha = "a" * 64
    manifest_sha = "b" * 64
    compat_sha = "f" * 64
    spec = StudyRunSpec(
        study_id="c12-c24-m6-dry-run-v1",
        queries=queries,
        arms=(
            ArmSpec("semantic", "PRIMARY"),
            ArmSpec("metadata", "PRIMARY"),
            ArmSpec("metadata_forced_top_k_sensitivity", "SENSITIVITY"),
        ),
        source_snapshot_digest=snapshot_sha,
        corpus_manifest_digest=manifest_sha,
        retrieval_config_digests=(
            ("semantic", "1" * 64),
            ("metadata", "2" * 64),
            ("metadata_forced_top_k_sensitivity", "3" * 64),
        ),
        model_tool_identity="synthetic-fake-embedder-dry-run-only",
        run_id="m6-dry-run-001",
        query_answerability=answerability,
        gallery_size=SYNTHETIC_GALLERY_SIZE,
        require_complete_query_answerability=True,
    )

    # Gap (a) negative check: incomplete query_answerability MUST fail closed.
    incomplete_spec = StudyRunSpec(
        study_id=spec.study_id,
        queries=spec.queries,
        arms=spec.arms,
        source_snapshot_digest=spec.source_snapshot_digest,
        corpus_manifest_digest=spec.corpus_manifest_digest,
        retrieval_config_digests=spec.retrieval_config_digests,
        model_tool_identity=spec.model_tool_identity,
        run_id=spec.run_id,
        query_answerability=answerability[:-1],
        gallery_size=SYNTHETIC_GALLERY_SIZE,
        require_complete_query_answerability=True,
    )
    incomplete_rejected = False
    try:
        run_study(incomplete_spec, (), run_seed=secrets.token_bytes(32))
    except ValueError as exc:
        if "INCOMPLETE_QUERY_ANSWERABILITY" in str(exc):
            incomplete_rejected = True
    assert incomplete_rejected, "Incomplete query_answerability must fail closed"

    target_video_by_query = {
        q.query_id: ((idx % SYNTHETIC_GALLERY_SIZE) + 1)
        for idx, q in enumerate(queries)
        if not q.confirmed_no_match
    }

    # Check 1: Verify 28-query shared-revision `run_study()` succeeds over the single
    # 5-video gallery (`|G|=5`) and intra-query conflicts still fail closed.
    shared_rev_pairs = []
    for idx, q in enumerate(queries):
        shared_rev_pairs.extend(_build_pairs_for_query(
            q, idx=idx, spec=spec, snapshot_sha=snapshot_sha,
            compat_sha=compat_sha, target_video_by_query=target_video_by_query,
            revision_suffix="",
        ))
    shared_seed = secrets.token_bytes(32)
    shared_initial = run_study(spec, shared_rev_pairs, run_seed=shared_seed)
    _check_blind_bundles(shared_initial.public_judgments, shared_seed, shared_initial)
    shared_adj, shared_ind = _build_synthetic_labels(shared_initial.private_resolvers, target_video_by_query)
    shared_labels = freeze_study_labels(shared_ind, shared_adj)
    shared_study = run_study(
        spec, shared_rev_pairs, run_seed=shared_seed,
        adjudicated_labels=shared_labels.adjudicated,
        independent_labels=shared_labels,
    )
    assert len(shared_study.ledger) == len(queries) * len(spec.arms)
    assert shared_study.primary_metrics_k5["gallery_size"] == SYNTHETIC_GALLERY_SIZE

    intra_query_conflict_rejected = False
    try:
        recompute_metrics(
            top_k=5,
            slots=(),
            labels={},
            queries=(queries[0],),
            arms=("semantic", "metadata"),
            execution_statuses={
                (queries[0].query_id, "semantic"): "COMPLETED",
                (queries[0].query_id, "metadata"): "COMPLETED",
            },
            video_rankings=(
                {
                    "kind": "video",
                    "query_id": queries[0].query_id,
                    "arm_id": "semantic",
                    "video_id": "syn-vid-01",
                    "source_revision_id": "syn-rev-01",
                    "judge_id": "neg-j-sem",
                    "rank": 1,
                },
                {
                    "kind": "video",
                    "query_id": queries[0].query_id,
                    "arm_id": "metadata",
                    "video_id": "syn-vid-01",
                    "source_revision_id": "syn-rev-01",
                    "judge_id": "neg-j-meta",
                    "rank": 1,
                },
            ),
            video_judgments={
                "neg-j-sem": {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"},
                "neg-j-meta": {"judgeability": "JUDGEABLE", "usefulness": "NOT_USEFUL"},
            },
        )
    except ValueError as exc:
        if "CONFLICTING_POOLED_VIDEO_LABELS" in str(exc):
            intra_query_conflict_rejected = True
    assert intra_query_conflict_rejected, "Intra-query cross-arm video label conflict must still raise"

    # Check 2: Per-query execution on the exact shared 5-video revisions (|G|=5)
    # proving Top-1/Top-3/Top-5/Top-10 behavior and per-query returned counts.
    per_query_top_k: dict[int, list[dict[str, Any]]] = {k: [] for k in (1, 3, 5, 10)}
    pooled_video_ind_rows: list[dict[str, Any]] = []
    pooled_moment_ind_rows: list[dict[str, Any]] = []
    for idx, q in enumerate(queries):
        q_spec = StudyRunSpec(
            study_id=spec.study_id,
            queries=(q,),
            arms=spec.arms,
            source_snapshot_digest=snapshot_sha,
            corpus_manifest_digest=manifest_sha,
            retrieval_config_digests=spec.retrieval_config_digests,
            model_tool_identity=spec.model_tool_identity,
            run_id=f"{spec.run_id}-{q.query_id}",
            query_answerability=((q.query_id, dict(answerability)[q.query_id]),),
            gallery_size=SYNTHETIC_GALLERY_SIZE,
            require_complete_query_answerability=True,
        )
        q_pairs = _build_pairs_for_query(
            q, idx=idx, spec=q_spec, snapshot_sha=snapshot_sha,
            compat_sha=compat_sha, target_video_by_query=target_video_by_query,
            revision_suffix="",
        )
        q_seed = secrets.token_bytes(32)
        q_init = run_study(q_spec, q_pairs, run_seed=q_seed)
        _check_blind_bundles(q_init.public_judgments, q_seed, q_init)
        q_adj, q_ind = _build_synthetic_labels(q_init.private_resolvers, target_video_by_query)
        q_labels = freeze_study_labels(q_ind, q_adj)
        q_study = run_study(
            q_spec, q_pairs, run_seed=q_seed,
            adjudicated_labels=q_labels.adjudicated,
            independent_labels=q_labels,
        )
        q_kind = {r["judge_id"]: r["kind"] for r in q_study.private_resolvers}
        for jid, (j1, j2) in q_labels.independent.items():
            row = {
                "judgeability_labels": (j1["judgeability"], j2["judgeability"]),
                "usefulness_labels": (j1["usefulness"], j2["usefulness"]),
            }
            if q_kind[jid] == "video":
                pooled_video_ind_rows.append(row)
            else:
                pooled_moment_ind_rows.append(row)

        for k, bundle in ((1, q_study.secondary_metrics_k1), (3, q_study.secondary_metrics_k3),
                          (5, q_study.primary_metrics_k5), (10, q_study.primary_metrics_k10)):
            sem_q = bundle["arm_metrics"]["semantic"]["per_query"][q.query_id]
            met_q = bundle["arm_metrics"]["metadata"]["per_query"][q.query_id]
            paired_q = bundle["paired_video_by_query"][q.query_id]
            per_query_top_k[k].append({
                "query_id": q.query_id,
                "category": categories[q.query_id],
                "answerability": dict(answerability)[q.query_id],
                "semantic_video_success": paired_q["semantic_success"],
                "metadata_video_success": paired_q["metadata_success"],
                "paired_difference": paired_q["difference"],
                "semantic_returned_videos": sem_q["returned_video_count"],
                "semantic_returned_moments": sem_q["returned_moment_count"],
                "metadata_returned_videos": met_q["returned_video_count"],
            })

    pooled_video_agreement = _compute_ordinal_agreement(pooled_video_ind_rows)
    pooled_moment_agreement = _compute_ordinal_agreement(pooled_moment_ind_rows)
    assert pooled_video_agreement["ordinal_weighted_agreement"]["LINEAR"]["status"] == "EVALUABLE"
    assert pooled_moment_agreement["ordinal_weighted_agreement"]["LINEAR"]["status"] == "EVALUABLE"

    # Check 3: Full 28-query single-call StudyRunSpec + direct recompute_metrics(top_k=1/3/5/10)
    # parity directly over the shared 5-video gallery revisions (|G|=5).
    scoped_pairs = []
    for idx, q in enumerate(queries):
        scoped_pairs.extend(_build_pairs_for_query(
            q, idx=idx, spec=spec, snapshot_sha=snapshot_sha,
            compat_sha=compat_sha, target_video_by_query=target_video_by_query,
            revision_suffix="",
        ))
    run_seed = secrets.token_bytes(32)
    initial = run_study(spec, scoped_pairs, run_seed=run_seed)
    _check_blind_bundles(initial.public_judgments, run_seed, initial)

    adjudicated, independent = _build_synthetic_labels(initial.private_resolvers, target_video_by_query)
    study_labels = freeze_study_labels(independent, adjudicated)
    assert isinstance(study_labels, StudyLabels)
    study = run_study(
        spec, scoped_pairs, run_seed=run_seed,
        adjudicated_labels=study_labels.adjudicated,
        independent_labels=study_labels,
    )

    moment_by_id = {m.candidate_id: m for p in scoped_pairs for m in p.temporal_candidates}
    video_judgments = {
        r["judge_id"]: study_labels.adjudicated[r["judge_id"]]
        for r in study.private_rankings
        if r["kind"] == "video" and r["judge_id"] in study_labels.adjudicated
    }
    moment_labels_by_cid = {
        r["candidate_id"]: study_labels.adjudicated[r["judge_id"]]
        for r in study.private_rankings
        if r["kind"] == "moment" and r["judge_id"] in study_labels.adjudicated
    }
    ind_video = {}
    ind_moment = {}
    judge_kind = {r["judge_id"]: r["kind"] for r in study.private_resolvers}
    for jid, (j1, j2) in study_labels.independent.items():
        row = {
            "judgeability_labels": (j1["judgeability"], j2["judgeability"]),
            "usefulness_labels": (j1["usefulness"], j2["usefulness"]),
        }
        if judge_kind[jid] == "video":
            ind_video[jid] = row
        else:
            ind_moment[jid] = row
    pair_statuses = {(r.query_id, r.arm_id): ("COMPLETED" if r.execution_status == "COMPLETED" else r.execution_status)
                     for r in study.ledger if r.arm_id in {"semantic", "metadata"}}
    abstentions = frozenset((r.query_id, r.arm_id) for r in study.ledger
                            if r.explicit_abstention and r.arm_id in {"semantic", "metadata"})

    direct_recompute = {}
    for k in (1, 3, 5, 10):
        v_rows = tuple(
            r for r in study.private_rankings
            if r["kind"] == "video" and r["arm_id"] in {"semantic", "metadata"} and r["rank"] <= k
        )
        s_rows = tuple(
            {"query_id": m.query_id, "arm_id": m.arm_id, "candidate_id": m.candidate_id, "rank": m.rank}
            for m in moment_by_id.values()
            if m.arm_id in {"semantic", "metadata"} and m.rank <= k
        )
        direct_recompute[k] = recompute_metrics(
            top_k=k,
            slots=s_rows,
            labels=moment_labels_by_cid,
            video_rankings=v_rows,
            video_judgments=video_judgments,
            queries=spec.queries,
            arms=("semantic", "metadata"),
            execution_statuses=pair_statuses,
            query_answerability=dict(spec.query_answerability),
            abstentions=abstentions,
            metadata_has_moment_localization=False,
            gallery_size=SYNTHETIC_GALLERY_SIZE,
            require_complete_query_answerability=True,
            independent_moment_labels=ind_moment,
            independent_video_labels=ind_video,
        )

    assert direct_recompute[1] == study.secondary_metrics_k1
    assert direct_recompute[3] == study.secondary_metrics_k3
    assert direct_recompute[5] == study.primary_metrics_k5
    assert direct_recompute[10] == study.primary_metrics_k10

    for bundle in (study.secondary_metrics_k1, study.secondary_metrics_k3,
                   study.primary_metrics_k5, study.primary_metrics_k10):
        assert bundle["gallery_size"] == SYNTHETIC_GALLERY_SIZE
        assert bundle["query_answerability_complete"] is True
        assert bundle["arm_metrics"]["semantic"]["frozen_query_count"] == 28
        assert bundle["arm_metrics"]["semantic"]["answerable_query_count"] == 22
        assert bundle["arm_metrics"]["semantic"]["confirmed_no_match_query_count"] == 5
        assert bundle["arm_metrics"]["semantic"]["unknown_or_unclassified_query_count"] == 1

    top_k_summary = {}
    for k, label in ((1, "top_1"), (3, "top_3"), (5, "top_5"), (10, "top_10")):
        m = direct_recompute[k]
        pq_rows = per_query_top_k[k]
        ans_rows = [r for r in pq_rows if r["answerability"] == "ANSWERABLE"]
        top_k_summary[label] = {
            "top_k": k,
            "gallery_size": m["gallery_size"],
            "semantic_mean_returned_videos": sum(r["semantic_returned_videos"] for r in pq_rows) / len(pq_rows),
            "semantic_mean_returned_moments": sum(r["semantic_returned_moments"] for r in pq_rows) / len(pq_rows),
            "metadata_mean_returned_videos": sum(r["metadata_returned_videos"] for r in pq_rows) / len(pq_rows),
            "paired_video_difference": _fraction_json(m["paired_video_difference"]),
            "answerable_paired_video_difference_mean": (
                sum(r["paired_difference"] for r in ans_rows) / len(ans_rows)
            ),
            "answerable_semantic_success_rate": (
                sum(r["semantic_video_success"] for r in ans_rows) / len(ans_rows)
            ),
            "answerable_metadata_success_rate": (
                sum(r["metadata_video_success"] for r in ans_rows) / len(ans_rows)
            ),
            "semantic_query_success": _fraction_json(m["arm_metrics"]["semantic"]["query_success"]),
            "metadata_query_success": _fraction_json(m["arm_metrics"]["metadata"]["query_success"]),
            "semantic_video_discovery_success": _fraction_json(m["arm_metrics"]["semantic"]["video_discovery_success"]),
            "metadata_video_discovery_success": _fraction_json(m["arm_metrics"]["metadata"]["video_discovery_success"]),
            "semantic_confirmed_no_match_any_result_rate": _fraction_json(
                m["arm_metrics"]["semantic"]["confirmed_no_match_any_result_rate"]
            ),
            "semantic_confirmed_no_match_judged_useful_rate": _fraction_json(
                m["arm_metrics"]["semantic"]["confirmed_no_match_judged_useful_rate"]
            ),
            "semantic_abstention_on_no_match": _fraction_json(m["arm_metrics"]["semantic"]["abstention"]),
        }

    k5 = study.primary_metrics_k5
    return {
        "schema_id": "vip07.m6_prep.c12_c24_dry_run.v1",
        "gold_accepted": False,
        "human_gold_accepted": False,
        "study_execution": "NOT_AUTHORIZED",
        "synthetic_only": True,
        "study_id": study.study_id,
        "artifact_digest": study.artifact_digest,
        "slot_counts": {
            "total_queries": len(queries),
            "categories": {
                cat: sum(1 for v in categories.values() if v == cat)
                for cat in ("CTX", "MOV", "PAR", "AMB", "NEG")
            },
            "answerability": {
                state: sum(1 for _q, s in answerability if s == state)
                for state in ("ANSWERABLE", "CONFIRMED_NO_MATCH", "UNKNOWN_OR_NOT_EVALUABLE")
            },
            "gallery_size": SYNTHETIC_GALLERY_SIZE,
            "total_pairs": len(study.ledger),
        },
        "gap_checks": {
            "gap_a_exhaustive_query_answerability_complete": True,
            "gap_a_incomplete_answerability_rejected": incomplete_rejected,
            "gap_b_top_1_top_3_recompute_parity_verified": True,
            "gap_c_independent_video_agreement_28q": _fraction_json(k5["video_ordinal_agreement"]),
            "gap_c_independent_moment_agreement_28q": _fraction_json(k5["moment_ordinal_agreement"]),
            "gap_c_pooled_per_query_video_agreement": _fraction_json(pooled_video_agreement),
            "gap_c_pooled_per_query_moment_agreement": _fraction_json(pooled_moment_agreement),
            "gap_d_public_bundle_count": len(study.public_judgments),
            "gap_d_zero_score_leakage_verified": True,
            "gap_d_run_seed_isolated_from_result": True,
        },
        "pre_c22_scorer_readiness_finding": {
            "status": "FIXED_AND_VERIFIED_SYNTHETIC",
            "shared_revision_multi_query_run_succeeded": True,
            "shared_revision_multi_query_collision_observed": False,
            "intra_query_conflict_negative_control_rejected": intra_query_conflict_rejected,
            "location": "src/vip_fvs/retrieval_study_adapter.py:738-785",
            "error_code": "CONFLICTING_POOLED_VIDEO_LABELS",
            "detail": (
                "recompute_metrics() now keys pooled_video_labels by "
                "(query_id, video_id, source_revision_id). The full 28-query shared-revision "
                "run_study() over |G|=5 succeeds with zero cross-query contamination while "
                "intra-query conflicts still fail closed with CONFLICTING_POOLED_VIDEO_LABELS."
            ),
        },
        "top_k_diagnostics": top_k_summary,
        "sensitivity_k5": _fraction_json(
            study.sensitivity_metrics_k5["paired_video_difference_semantic_vs_forced_top_k"]
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run non-invasive C12/C21-C24 synthetic dry-run prep")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional path to write JSON summary")
    args = parser.parse_args(argv)
    report = run_dry_run()
    encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
