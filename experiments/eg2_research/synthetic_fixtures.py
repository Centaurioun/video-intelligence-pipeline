"""Deterministic, non-interfering M2 synthetic multi-video & image fixture suite.

Zero real media, zero FFmpeg calls, zero model weights, and zero network calls.
Generates group-disjoint ``train``/``val``/``test`` splits with CFR & VFR rational
``TemporalCoordinate`` provenance, derived-asset links, multilingual ``FR``/``EN``/``TR``
queries, explicit ``STRICT``/``BROAD_ONLY``/``IRRELEVANT``/``UNKNOWN``/``UNJUDGED``/``NO_POSITIVE``
judgments, isolated 768-D L2-normalized float32 spaces, lexical sidecar records, and
end-to-end reproducibility verification.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import tempfile
from typing import Any, Mapping, Sequence

import numpy as np

from eg2_research.baselines import (
    FrozenVectorReranker,
    LexicalSidecarIndex,
    expand_query_variants,
    normalize_embedding,
    rrf_fuse,
)
from eg2_research.contracts import (
    ConceptSpec,
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    RightsRecord,
    SampleRecord,
    TripletRecord,
    validate_dataset_bundle,
    validate_group_disjoint_splits,
)
from eg2_research.eval_harness import (
    ArmEvaluationReport,
    RankedRow,
    compare_arms,
    evaluate_arm_rankings,
)
from eg2_research.ft0_package import (
    FT0AuthorizationPacket,
    FT0Config,
    run_ft0_dry_run,
)
from eg2_research.provenance import (
    SpaceBinding,
    TemporalCoordinate,
    assert_space_isolated,
    build_eg2_space,
)
from gate1.canonical_json import sha256_digest

EMBEDDING_DIM: int = 768
DEFAULT_M2_SEED: int = 20261204


@dataclass(frozen=True)
class M2SyntheticSuite:
    """Complete deterministic synthetic fixture bundle, isolated spaces, vectors, and lexical rows."""

    bundle: DatasetBundle
    vectors_by_space: Mapping[str, Mapping[str, np.ndarray]]
    lexical_docs: tuple[Mapping[str, Any], ...]
    base_space: SpaceBinding
    adapted_space: SpaceBinding
    suite_digest: str


@dataclass(frozen=True)
class M2VerificationReceipt:
    """Deterministic reproducibility and pipeline verification receipt for M2 synthetic fixtures."""

    valid: bool
    seed: int
    deterministic_digest_match: bool
    suite_digest: str
    baseline_report_digest: str
    b1_report_digest: str
    ft0_dry_run_digest: str
    synthetic_only: bool
    execution_status: str


def _sha256_unit_vector(tag: str, dim: int = EMBEDDING_DIM) -> np.ndarray:
    """Generate a deterministic L2-normalized float32 vector from SHA-256 bytes."""
    raw = bytearray()
    counter = 0
    needed = dim * 4
    while len(raw) < needed:
        raw.extend(hashlib.sha256(f"{tag}:{counter}".encode("utf-8")).digest())
        counter += 1
    ints = np.frombuffer(bytes(raw[:needed]), dtype=np.uint32).astype(np.float64)
    vec = (ints / 2147483647.5) - 1.0
    norm = float(np.linalg.norm(vec))
    if norm == 0.0:
        vec[0] = 1.0
    else:
        vec = vec / norm
    normed, _ = normalize_embedding(vec.astype(np.float32))
    return normed


def _blended_concept_vector(
    *,
    seed: int,
    space_id: str,
    item_id: str,
    concept_id: str | None,
    concept_weight: float,
    dim: int = EMBEDDING_DIM,
) -> np.ndarray:
    """Blend a deterministic per-(space_id, concept_id) signal with per-item SHA-256 noise."""
    noise = _sha256_unit_vector(f"seed={seed}:space={space_id}:item={item_id}", dim=dim).astype(
        np.float64
    )
    if concept_id is None:
        normed, _ = normalize_embedding(noise.astype(np.float32))
        return normed
    signal = _sha256_unit_vector(
        f"seed={seed}:space={space_id}:concept={concept_id}", dim=dim
    ).astype(np.float64)
    combined = concept_weight * signal + (1.0 - concept_weight) * noise
    normed, _ = normalize_embedding(combined.astype(np.float32))
    return normed


def _build_concepts() -> tuple[ConceptSpec, ...]:
    return (
        ConceptSpec(
            concept_id="arabesque",
            canonical_fr="arabesque",
            family="static_pose",
            en_description="ballet dancer standing on one supporting leg with working leg extended straight behind",
            tr_aliases=("arabesk",),
            required_visible_evidence="supporting leg grounded and rear working leg straight behind torso",
            hard_negatives=("attitude_derriere", "arabesk_music"),
        ),
        ConceptSpec(
            concept_id="attitude_derriere",
            canonical_fr="attitude derrière",
            family="static_pose",
            en_description="ballet dancer standing on one leg with raised bent working leg behind",
            tr_aliases=("atitüd", "atitud"),
            required_visible_evidence="supporting leg grounded and rear working leg visibly bent at the knee",
            hard_negatives=("arabesque",),
        ),
        ConceptSpec(
            concept_id="retire",
            canonical_fr="retiré",
            family="static_pose",
            en_description="ballet dancer holding pointed working foot near the supporting knee",
            tr_aliases=("retire",),
            required_visible_evidence="working foot touching or held beside supporting knee with turned-out thigh",
            hard_negatives=("plie",),
        ),
        ConceptSpec(
            concept_id="plie",
            canonical_fr="plié",
            family="static_pose",
            en_description="ballet dancer bending both knees with turned-out legs and grounded feet",
            tr_aliases=("pile", "pliye"),
            required_visible_evidence="both knees bent outward while feet remain grounded",
            hard_negatives=("retire",),
        ),
        ConceptSpec(
            concept_id="developpe",
            canonical_fr="développé",
            family="dynamic_motion",
            en_description="ballet dancer unfolding working leg smoothly from knee level into full extension",
            tr_aliases=("develope", "developpe"),
            required_visible_evidence="continuous unfolding transition from knee height to straight extension",
            hard_negatives=("arabesque",),
        ),
        ConceptSpec(
            concept_id="pirouette",
            canonical_fr="pirouette",
            family="dynamic_motion",
            en_description="ballet dancer spinning in a controlled full turn on one supporting leg",
            tr_aliases=("piruet", "pirüet"),
            required_visible_evidence="continuous rotational turn around vertical axis on one supporting foot",
            hard_negatives=("saute",),
        ),
        ConceptSpec(
            concept_id="saute",
            canonical_fr="sauté",
            family="dynamic_motion",
            en_description="ballet dancer jumping airborne from takeoff through midair apex and landing",
            tr_aliases=("saute",),
            required_visible_evidence="clear airborne suspension phase between takeoff and landing",
            hard_negatives=("pirouette",),
        ),
        ConceptSpec(
            concept_id="barre_practice",
            canonical_fr="exercice à la barre",
            family="setting_garment",
            en_description="ballet rehearsal studio setting with dancers positioned along a wooden barre",
            tr_aliases=("bar çalışması",),
            required_visible_evidence="studio barre present without isolated solo pose prominence",
            hard_negatives=("pirouette",),
        ),
        ConceptSpec(
            concept_id="arabesk_music",
            canonical_fr="musique arabesk",
            family="non_ballet",
            en_description="Turkish arabesk music concert stage performance without classical ballet choreography",
            tr_aliases=("arabesk müzik",),
            required_visible_evidence="vocalist or instrumentalist concert stage with no ballet technique",
            hard_negatives=("arabesque",),
        ),
        ConceptSpec(
            concept_id="unknown_pose",
            canonical_fr="mouvement indéterminé",
            family="unknown",
            en_description="ambiguous dark silhouette where classical ballet pose cannot be determined",
            tr_aliases=("belirsiz hareket",),
            required_visible_evidence="insufficient visual visibility to classify pose or motion",
            hard_negatives=(),
        ),
    )


def _cfr_30(offset: int) -> TemporalCoordinate:
    start = 90 + offset * 30
    return TemporalCoordinate(
        stream_index=0,
        timebase_num=1,
        timebase_den=30,
        start_pts=start,
        end_pts_exclusive=start + 150,
        selected_frame_pts=(start, start + 30, start + 60, start + 90, start + 120),
        allow_duplicate_pts=False,
        time_domain="SOURCE_PTS",
    )


def _cfr_90k(offset: int) -> TemporalCoordinate:
    start = 180_000 + offset * 90_000
    return TemporalCoordinate(
        stream_index=0,
        timebase_num=1,
        timebase_den=90000,
        start_pts=start,
        end_pts_exclusive=start + 450_000,
        selected_frame_pts=(
            start,
            start + 90_000,
            start + 180_000,
            start + 270_000,
            start + 360_000,
        ),
        allow_duplicate_pts=False,
        time_domain="SOURCE_PTS",
    )


def _vfr_ntsc(offset: int) -> TemporalCoordinate:
    start = 300 + offset * 45
    return TemporalCoordinate(
        stream_index=0,
        timebase_num=1001,
        timebase_den=30000,
        start_pts=start,
        end_pts_exclusive=start + 180,
        selected_frame_pts=(start, start + 33, start + 67, start + 102, start + 139),
        allow_duplicate_pts=False,
        time_domain="SOURCE_PTS",
    )


def build_m2_synthetic_fixture_suite(seed: int = DEFAULT_M2_SEED) -> M2SyntheticSuite:
    """Build a complete, deterministic, offline M2 synthetic multi-video & image fixture suite."""
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an exact integer")

    # Distinct isolated semantic spaces: B0 (frozen baseline) and FT0/FT1/FT2 (adapted).
    base_space = build_eg2_space(
        model_identity="google/embeddinggemma-2",
        frozen_revision="eg2-base-synthetic-v1",
        weights_sha256=sha256_digest({"space": "B0", "seed": seed}),
        processor_digest=sha256_digest({"processor": "eg2-base-proc-v1", "seed": seed}),
        image_preprocessing_digest=sha256_digest({"img_proc": "synthetic-140t-v1"}),
        text_preprocessing_contract="prompt=Retrieval-query",
        embedding_dim=EMBEDDING_DIM,
        dtype="float32",
        normalization="l2",
        arm_id="B0",
        space_role="baseline_frozen",
    )
    ft0_ckpt = sha256_digest({"checkpoint": "FT0", "seed": seed})
    ft0_space = build_eg2_space(
        model_identity="google/embeddinggemma-2",
        frozen_revision="eg2-ft0-synthetic-v1",
        weights_sha256=ft0_ckpt,
        processor_digest=sha256_digest({"processor": "eg2-base-proc-v1", "seed": seed}),
        image_preprocessing_digest=sha256_digest({"img_proc": "synthetic-140t-v1"}),
        text_preprocessing_contract="prompt=Retrieval-query",
        embedding_dim=EMBEDDING_DIM,
        dtype="float32",
        normalization="l2",
        arm_id="FT0",
        space_role="adapted_isolated",
        base_space_id=base_space.space_id,
        checkpoint_sha256=ft0_ckpt,
    )
    ft1_ckpt = sha256_digest({"checkpoint": "FT1", "seed": seed})
    ft1_space = build_eg2_space(
        model_identity="google/embeddinggemma-2",
        frozen_revision="eg2-ft1-synthetic-v1",
        weights_sha256=ft1_ckpt,
        processor_digest=sha256_digest({"processor": "eg2-base-proc-v1", "seed": seed}),
        image_preprocessing_digest=sha256_digest({"img_proc": "synthetic-140t-v1"}),
        text_preprocessing_contract="prompt=Retrieval-query",
        embedding_dim=EMBEDDING_DIM,
        dtype="float32",
        normalization="l2",
        arm_id="FT1",
        space_role="adapted_isolated",
        base_space_id=base_space.space_id,
        checkpoint_sha256=ft1_ckpt,
    )
    ft2_ckpt = sha256_digest({"checkpoint": "FT2", "seed": seed})
    ft2_space = build_eg2_space(
        model_identity="google/embeddinggemma-2",
        frozen_revision="eg2-ft2-synthetic-v1",
        weights_sha256=ft2_ckpt,
        processor_digest=sha256_digest({"processor": "eg2-base-proc-v1", "seed": seed}),
        image_preprocessing_digest=sha256_digest({"img_proc": "synthetic-140t-v1"}),
        text_preprocessing_contract="prompt=Retrieval-query",
        embedding_dim=EMBEDDING_DIM,
        dtype="float32",
        normalization="l2",
        arm_id="FT2",
        space_role="adapted_isolated",
        base_space_id=base_space.space_id,
        checkpoint_sha256=ft2_ckpt,
    )
    for adapted in (ft0_space, ft1_space, ft2_space):
        assert_space_isolated(base_space, adapted)

    rights = RightsRecord(
        rights_cleared=True,
        training_cleared=True,
        cloud_transfer_cleared=False,
        minors_excluded=True,
        license_or_grant_ref="synthetic-fixture-cc0-v1",
        pii_redacted=True,
    )

    # (sample_id, source_id, group_id, split, modality, temporal, derived_from, concept_id)
    sample_specs: tuple[
        tuple[str, str, str, str, str, TemporalCoordinate | None, str | None, str], ...
    ] = (
        # train split (7 distinct groups, 8 distinct sources, 10 samples)
        ("fixture-smp-001", "fixture-src-001", "fixture-grp-tr-01", "train", "image", None, None, "arabesque"),
        ("fixture-smp-002", "fixture-src-002", "fixture-grp-tr-02", "train", "video", _cfr_30(1), None, "attitude_derriere"),
        ("fixture-smp-003", "fixture-src-003", "fixture-grp-tr-03", "train", "image", None, None, "retire"),
        ("fixture-smp-004", "fixture-src-004", "fixture-grp-tr-04", "train", "video", _vfr_ntsc(1), None, "plie"),
        ("fixture-smp-005", "fixture-src-005", "fixture-grp-tr-05", "train", "video", _cfr_90k(1), None, "developpe"),
        ("fixture-smp-006", "fixture-src-006", "fixture-grp-tr-06", "train", "video", _vfr_ntsc(2), None, "pirouette"),
        ("fixture-smp-007", "fixture-src-007", "fixture-grp-tr-07", "train", "video", _cfr_30(2), None, "saute"),
        ("fixture-smp-008", "fixture-src-008", "fixture-grp-tr-01", "train", "image", None, "fixture-smp-001", "arabesque"),
        ("fixture-smp-009", "fixture-src-001", "fixture-grp-tr-01", "train", "video", _cfr_90k(2), None, "barre_practice"),
        ("fixture-smp-010", "fixture-src-002", "fixture-grp-tr-02", "train", "image", None, None, "arabesk_music"),
        # val split (4 distinct groups, 4 distinct sources, 5 samples)
        ("fixture-smp-011", "fixture-src-009", "fixture-grp-va-01", "val", "image", None, None, "arabesque"),
        ("fixture-smp-012", "fixture-src-010", "fixture-grp-va-02", "val", "video", _cfr_30(3), None, "developpe"),
        ("fixture-smp-013", "fixture-src-011", "fixture-grp-va-03", "val", "video", _vfr_ntsc(3), None, "pirouette"),
        ("fixture-smp-014", "fixture-src-012", "fixture-grp-va-04", "val", "image", None, None, "plie"),
        ("fixture-smp-015", "fixture-src-009", "fixture-grp-va-01", "val", "video", _cfr_90k(3), "fixture-smp-011", "arabesque"),
        # test split (7 distinct groups, 12 distinct sources, 14 samples)
        ("fixture-smp-016", "fixture-src-013", "fixture-grp-te-01", "test", "image", None, None, "arabesque"),
        ("fixture-smp-017", "fixture-src-014", "fixture-grp-te-02", "test", "video", _cfr_30(4), None, "arabesque"),
        ("fixture-smp-018", "fixture-src-015", "fixture-grp-te-03", "test", "image", None, None, "attitude_derriere"),
        ("fixture-smp-019", "fixture-src-016", "fixture-grp-te-04", "test", "image", None, None, "retire"),
        ("fixture-smp-020", "fixture-src-017", "fixture-grp-te-05", "test", "image", None, None, "plie"),
        ("fixture-smp-021", "fixture-src-018", "fixture-grp-te-06", "test", "video", _vfr_ntsc(4), None, "developpe"),
        ("fixture-smp-022", "fixture-src-019", "fixture-grp-te-07", "test", "video", _cfr_90k(4), None, "pirouette"),
        ("fixture-smp-023", "fixture-src-020", "fixture-grp-te-01", "test", "video", _vfr_ntsc(5), None, "saute"),
        ("fixture-smp-024", "fixture-src-021", "fixture-grp-te-02", "test", "video", _cfr_30(5), None, "arabesk_music"),
        ("fixture-smp-025", "fixture-src-022", "fixture-grp-te-03", "test", "image", None, None, "barre_practice"),
        ("fixture-smp-026", "fixture-src-023", "fixture-grp-te-04", "test", "video", _cfr_90k(5), "fixture-smp-019", "retire"),
        ("fixture-smp-027", "fixture-src-024", "fixture-grp-te-05", "test", "image", None, "fixture-smp-020", "plie"),
        ("fixture-smp-028", "fixture-src-013", "fixture-grp-te-01", "test", "video", _vfr_ntsc(6), None, "unknown_pose"),
        ("fixture-smp-029", "fixture-src-014", "fixture-grp-te-02", "test", "image", None, None, "saute"),
    )

    samples: list[SampleRecord] = []
    split_by_sample_id: dict[str, str] = {}
    sample_concept: dict[str, str] = {}

    for (
        sample_id,
        source_id,
        group_id,
        split_name,
        modality,
        temporal,
        derived_from,
        concept_id,
    ) in sample_specs:
        rev_sha = sha256_digest({"seed": seed, "source_id": source_id})
        samples.append(
            SampleRecord(
                sample_id=sample_id,
                source_id=source_id,
                source_revision_sha256=rev_sha,
                group_id=group_id,
                performer_group_id=f"perf-{group_id}",
                session_id=f"sess-{group_id}",
                derived_from_asset_id=derived_from,
                modality=modality,  # type: ignore[arg-type]
                temporal=temporal,
                rights=rights,
                synthetic_only=True,
            )
        )
        split_by_sample_id[sample_id] = split_name
        sample_concept[sample_id] = concept_id

    validated_splits = validate_group_disjoint_splits(samples, split_by_sample_id)

    concepts = _build_concepts()
    concepts_by_id = {c.concept_id: c for c in concepts}

    queries: tuple[QuerySpec, ...] = (
        QuerySpec(
            query_id="fixture-qry-01",
            text="arabesque",
            language="FR",
            concept_id="arabesque",
            modality="image",
            judged_pool_complete=True,
            has_positive=True,
        ),
        QuerySpec(
            query_id="fixture-qry-02",
            text="arabesk",
            language="TR",
            concept_id="arabesque",
            modality="both",
            judged_pool_complete=False,
            has_positive=True,
        ),
        QuerySpec(
            query_id="fixture-qry-03",
            text="ballet dancer standing on one leg with raised bent working leg behind attitude derrière",
            language="EN",
            concept_id="attitude_derriere",
            modality="image",
            judged_pool_complete=True,
            has_positive=True,
        ),
        QuerySpec(
            query_id="fixture-qry-04",
            text="retiré",
            language="FR",
            concept_id="retire",
            modality="both",
            judged_pool_complete=True,
            has_positive=True,
        ),
        QuerySpec(
            query_id="fixture-qry-05",
            text="pile",
            language="TR",
            concept_id="plie",
            modality="image",
            judged_pool_complete=True,
            has_positive=True,
        ),
        QuerySpec(
            query_id="fixture-qry-06",
            text="développé unfolding leg extension",
            language="FR",
            concept_id="developpe",
            modality="video",
            judged_pool_complete=True,
            has_positive=True,
        ),
        QuerySpec(
            query_id="fixture-qry-07",
            text="pirüet",
            language="TR",
            concept_id="pirouette",
            modality="video",
            judged_pool_complete=True,
            has_positive=True,
        ),
        QuerySpec(
            query_id="fixture-qry-08",
            text="ballet dancer jumping airborne midair apex sauté",
            language="EN",
            concept_id="saute",
            modality="video",
            judged_pool_complete=True,
            has_positive=True,
        ),
        QuerySpec(
            query_id="fixture-qry-09",
            text="arabesk music concert stage non ballet control",
            language="EN",
            concept_id="arabesk_music",
            modality="video",
            judged_pool_complete=True,
            has_positive=False,
        ),
        QuerySpec(
            query_id="fixture-qry-10",
            text="dark stage silhouette unjudged control",
            language="EN",
            concept_id="unknown_pose",
            modality="both",
            judged_pool_complete=False,
            has_positive=None,
        ),
    )

    test_sample_ids = tuple(
        s.sample_id for s in samples if validated_splits[s.sample_id] == "test"
    )

    judgments: list[JudgmentRecord] = []
    for q in queries:
        if q.query_id == "fixture-qry-10":
            # Explicit UNJUDGED query preserving UNJUDGED record with grade=None.
            judgments.append(
                JudgmentRecord(
                    query_id=q.query_id,
                    sample_id="fixture-smp-028",
                    reviewer_id="synthetic-reviewer-v1",
                    relevance_state="UNJUDGED",
                    grade=None,
                    evidence_class=None,
                    evidence_status="SYNTHETIC_FIXTURE",
                    rubric_version="v1",
                    synthetic_only=True,
                )
            )
            continue

        if q.query_id == "fixture-qry-09":
            # Explicit NO_POSITIVE control query: entire test pool is judged IRRELEVANT (grade=0).
            for sid in test_sample_ids:
                judgments.append(
                    JudgmentRecord(
                        query_id=q.query_id,
                        sample_id=sid,
                        reviewer_id="synthetic-reviewer-v1",
                        relevance_state="IRRELEVANT",
                        grade=0,
                        evidence_class=None,
                        evidence_status="SYNTHETIC_FIXTURE",
                        rubric_version="v1",
                        synthetic_only=True,
                    )
                )
            continue

        for sid in test_sample_ids:
            cand_concept = sample_concept[sid]
            if q.query_id == "fixture-qry-02" and sid == "fixture-smp-028":
                # Explicit UNKNOWN candidate judgment with grade=None (never coerced to 0).
                judgments.append(
                    JudgmentRecord(
                        query_id=q.query_id,
                        sample_id=sid,
                        reviewer_id="synthetic-reviewer-v1",
                        relevance_state="UNKNOWN",
                        grade=None,
                        evidence_class=None,
                        evidence_status="SYNTHETIC_FIXTURE",
                        rubric_version="v1",
                        synthetic_only=True,
                    )
                )
                continue

            if cand_concept == q.concept_id:
                rel_state = "STRICT"
                grade = 3
            elif cand_concept == "barre_practice":
                rel_state = "BROAD_ONLY"
                grade = 1
            else:
                rel_state = "IRRELEVANT"
                grade = 0

            judgments.append(
                JudgmentRecord(
                    query_id=q.query_id,
                    sample_id=sid,
                    reviewer_id="synthetic-reviewer-v1",
                    relevance_state=rel_state,
                    grade=grade,
                    evidence_class=None,
                    evidence_status="SYNTHETIC_FIXTURE",
                    rubric_version="v1",
                    synthetic_only=True,
                )
            )

    # Concept-disjoint train triplets so MNRL batches remain collision-free at batch_size > 1.
    triplets: tuple[TripletRecord, ...] = (
        TripletRecord(
            triplet_id="fixture-trp-01",
            anchor_query="arabesque",
            concept_id="arabesque",
            positive_sample_id="fixture-smp-001",
            negative_sample_id="fixture-smp-003",
            split="train",
            hard_negative_type="pose_confusion_attitude_derriere",
        ),
        TripletRecord(
            triplet_id="fixture-trp-02",
            anchor_query="attitude derrière",
            concept_id="attitude_derriere",
            positive_sample_id="fixture-smp-002",
            negative_sample_id="fixture-smp-001",
            split="train",
            hard_negative_type="pose_confusion_arabesque",
        ),
        TripletRecord(
            triplet_id="fixture-trp-03",
            anchor_query="retiré",
            concept_id="retire",
            positive_sample_id="fixture-smp-003",
            negative_sample_id="fixture-smp-004",
            split="train",
            hard_negative_type="pose_confusion_plie",
        ),
        TripletRecord(
            triplet_id="fixture-trp-04",
            anchor_query="plié",
            concept_id="plie",
            positive_sample_id="fixture-smp-004",
            negative_sample_id="fixture-smp-003",
            split="train",
            hard_negative_type="pose_confusion_retire",
        ),
        TripletRecord(
            triplet_id="fixture-trp-05",
            anchor_query="développé",
            concept_id="developpe",
            positive_sample_id="fixture-smp-005",
            negative_sample_id="fixture-smp-009",
            split="train",
            hard_negative_type="setting_garment_confusion",
        ),
        TripletRecord(
            triplet_id="fixture-trp-06",
            anchor_query="pirouette",
            concept_id="pirouette",
            positive_sample_id="fixture-smp-006",
            negative_sample_id="fixture-smp-007",
            split="train",
            hard_negative_type="dynamic_motion_confusion_saute",
        ),
        TripletRecord(
            triplet_id="fixture-trp-07",
            anchor_query="sauté",
            concept_id="saute",
            positive_sample_id="fixture-smp-007",
            negative_sample_id="fixture-smp-010",
            split="train",
            hard_negative_type="non_ballet_arabesk_music",
        ),
    )

    bundle = DatasetBundle(
        bundle_id=f"m2-synthetic-bundle-seed-{seed}",
        samples=tuple(samples),
        concepts=concepts,
        queries=queries,
        judgments=tuple(judgments),
        triplets=triplets,
        split_by_sample_id=validated_splits,
        synthetic_only=True,
        human_gold_accepted=False,
    )
    bundle_validation = validate_dataset_bundle(bundle, require_training_rights=True)
    if not bundle_validation.valid:
        raise RuntimeError(
            f"Generated M2 synthetic bundle failed validation: {bundle_validation.errors}"
        )

    # Isolated 768-D L2-normalized float32 vectors per (space_id, item_id).
    # Omit triplet_id keys here so cli._build_rankings_for_bundle falls back cleanly
    # to positive_sample_id without triggering NumPy array truthiness on `or`.
    spaces = (base_space, ft0_space, ft1_space, ft2_space)
    vectors_by_space: dict[str, dict[str, np.ndarray]] = {}
    for space_idx, space_binding in enumerate(spaces):
        sid_space = space_binding.space_id
        space_map: dict[str, np.ndarray] = {}
        # Adapted spaces get slightly sharper concept alignment in synthetic space while staying isolated.
        sample_weight = 0.65 if space_idx == 0 else min(0.85, 0.70 + 0.03 * space_idx)
        query_weight = 0.72 if space_idx == 0 else min(0.88, 0.76 + 0.03 * space_idx)
        for sample in samples:
            space_map[sample.sample_id] = _blended_concept_vector(
                seed=seed,
                space_id=sid_space,
                item_id=sample.sample_id,
                concept_id=sample_concept[sample.sample_id],
                concept_weight=sample_weight,
            )
        for query in queries:
            space_map[query.query_id] = _blended_concept_vector(
                seed=seed,
                space_id=sid_space,
                item_id=query.query_id,
                concept_id=query.concept_id,
                concept_weight=query_weight,
            )
        vectors_by_space[sid_space] = space_map

    gen_id = f"gen-{base_space.space_id[:12]}"
    lexical_rows: list[dict[str, Any]] = []
    for sample in samples:
        c = concepts_by_id[sample_concept[sample.sample_id]]
        aliases = " ".join(c.tr_aliases)
        text = (
            f"{c.canonical_fr} {c.en_description} {aliases} "
            f"{sample.modality} {sample.sample_id}"
        )
        lexical_rows.append(
            {
                "candidate_id": sample.sample_id,
                "generation_id": gen_id,
                "text": text,
                "active": True,
                "concept_id": c.concept_id,
                "split": validated_splits[sample.sample_id],
            }
        )
    lexical_docs = tuple(lexical_rows)

    vector_digests = {
        space_id: {
            item_id: hashlib.sha256(np.ascontiguousarray(vec).tobytes()).hexdigest()
            for item_id, vec in sorted(space_vecs.items())
        }
        for space_id, space_vecs in sorted(vectors_by_space.items())
    }
    suite_digest = sha256_digest(
        {
            "seed": seed,
            "dataset_digest": bundle_validation.dataset_digest,
            "split_digest": bundle_validation.split_digest,
            "base_space_id": base_space.space_id,
            "adapted_space_id": ft0_space.space_id,
            "space_ids": [sp.space_id for sp in spaces],
            "vector_digests": vector_digests,
            "lexical_docs": list(lexical_docs),
        }
    )

    return M2SyntheticSuite(
        bundle=bundle,
        vectors_by_space=vectors_by_space,
        lexical_docs=lexical_docs,
        base_space=base_space,
        adapted_space=ft0_space,
        suite_digest=suite_digest,
    )


def _evaluate_suite_arms(
    suite: M2SyntheticSuite,
) -> tuple[ArmEvaluationReport, ArmEvaluationReport, ArmEvaluationReport]:
    """Run B0, B1, and R0 evaluation on the synthetic test split using baselines + eval_harness."""
    bundle = suite.bundle
    base_space_id = suite.base_space.space_id
    space_vecs = suite.vectors_by_space[base_space_id]
    test_sample_ids = sorted(
        s.sample_id
        for s in bundle.samples
        if bundle.split_by_sample_id.get(s.sample_id) == "test"
    )

    sidecar = LexicalSidecarIndex(":memory:")
    try:
        for doc in suite.lexical_docs:
            cid = str(doc["candidate_id"])
            if cid in test_sample_ids:
                sidecar.add_document(
                    cid,
                    str(doc["generation_id"]),
                    str(doc["text"]),
                    active=bool(doc.get("active", True)),
                )

        reranker = FrozenVectorReranker()
        train_features: list[list[float]] = []
        train_labels: list[float] = []
        for triplet in bundle.triplets:
            if triplet.split != "train":
                continue
            p_vec = space_vecs[triplet.positive_sample_id]
            n_vec = space_vecs[triplet.negative_sample_id]
            train_features.append(
                [float(np.dot(p_vec, p_vec)), float(np.mean(np.abs(p_vec - p_vec)))]
            )
            train_labels.append(1.0)
            train_features.append(
                [float(np.dot(p_vec, n_vec)), float(np.mean(np.abs(p_vec - n_vec)))]
            )
            train_labels.append(0.0)
        reranker.fit_pairwise_numpy(
            np.asarray(train_features, dtype=np.float64),
            np.asarray(train_labels, dtype=np.float64),
            lr=0.2,
            steps=40,
        )

        b0_rankings: dict[str, list[RankedRow]] = {}
        b1_rankings: dict[str, list[RankedRow]] = {}
        r0_rankings: dict[str, list[RankedRow]] = {}

        for query in bundle.queries:
            q_vec = space_vecs[query.query_id]
            scored_b0 = [
                (cid, float(np.dot(q_vec, space_vecs[cid]))) for cid in test_sample_ids
            ]
            scored_b0.sort(key=lambda item: (-item[1], item[0]))
            b0_rankings[query.query_id] = [
                RankedRow(candidate_id=cid, rank=idx, score=score, space_id=base_space_id)
                for idx, (cid, score) in enumerate(scored_b0, start=1)
            ]

            expansion = expand_query_variants(query.text, max_variants=4)
            ranked_arms: dict[str, list[str]] = {
                "dense_b0": [cid for cid, _ in scored_b0],
            }
            for v_idx, variant in enumerate(expansion.variants):
                lex_hits = sidecar.search(variant, top_k=max(10, len(test_sample_ids)))
                if lex_hits:
                    ranked_arms[f"lex_{v_idx}"] = [hit.candidate_id for hit in lex_hits]
            fused = rrf_fuse(ranked_arms, k=60, top_k=max(10, len(test_sample_ids)))
            fused_ids = {item.candidate_id for item in fused}
            b1_rows = [
                RankedRow(
                    candidate_id=item.candidate_id,
                    rank=item.rank,
                    score=item.rrf_score,
                    space_id=base_space_id,
                )
                for item in fused
            ]
            next_rank = len(b1_rows) + 1
            for cid, _ in scored_b0:
                if cid not in fused_ids:
                    b1_rows.append(
                        RankedRow(
                            candidate_id=cid,
                            rank=next_rank,
                            score=0.0,
                            space_id=base_space_id,
                        )
                    )
                    next_rank += 1
            b1_rankings[query.query_id] = b1_rows

            feats = np.asarray(
                [
                    [
                        float(np.dot(q_vec, space_vecs[cid])),
                        float(np.mean(np.abs(q_vec - space_vecs[cid]))),
                    ]
                    for cid, _ in scored_b0
                ],
                dtype=np.float64,
            )
            r0_scores = reranker.score_candidates(feats)
            scored_r0 = [
                (scored_b0[i][0], float(r0_scores[i])) for i in range(len(scored_b0))
            ]
            scored_r0.sort(key=lambda item: (-item[1], item[0]))
            r0_rankings[query.query_id] = [
                RankedRow(candidate_id=cid, rank=idx, score=score, space_id=base_space_id)
                for idx, (cid, score) in enumerate(scored_r0, start=1)
            ]

        b0_report = evaluate_arm_rankings(
            bundle,
            arm_id="B0",
            space_id=base_space_id,
            query_space_id=base_space_id,
            rankings_by_query=b0_rankings,
            split="test",
        )
        b1_report = evaluate_arm_rankings(
            bundle,
            arm_id="B1",
            space_id=base_space_id,
            query_space_id=base_space_id,
            rankings_by_query=b1_rankings,
            split="test",
        )
        r0_report = evaluate_arm_rankings(
            bundle,
            arm_id="R0",
            space_id=base_space_id,
            query_space_id=base_space_id,
            rankings_by_query=r0_rankings,
            split="test",
        )
        _ = compare_arms(b0_report, b1_report)
        _ = compare_arms(b0_report, r0_report)
        return b0_report, b1_report, r0_report
    finally:
        sidecar.close()


def verify_m2_synthetic_suite(
    seed: int = DEFAULT_M2_SEED,
    output_dir: Path | str | None = None,
) -> M2VerificationReceipt:
    """Build the M2 suite twice and verify bit-identical digests across eval and FT0 dry-run."""
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an exact integer")

    suite_a = build_m2_synthetic_fixture_suite(seed=seed)
    suite_b = build_m2_synthetic_fixture_suite(seed=seed)

    val_a = validate_dataset_bundle(suite_a.bundle, require_training_rights=True)
    val_b = validate_dataset_bundle(suite_b.bundle, require_training_rights=True)

    b0_a, b1_a, r0_a = _evaluate_suite_arms(suite_a)
    b0_b, b1_b, r0_b = _evaluate_suite_arms(suite_b)

    ft0_config = FT0Config(
        seed=seed,
        isolated_output_dir=f"outputs/eg2_research/m2_verify_seed_{seed}/ft0_isolated_checkpoint",
    )
    ft0_auth = FT0AuthorizationPacket()

    from dataclasses import replace as _dc_replace

    def _image_only_ft0_bundle(b: DatasetBundle) -> DatasetBundle:
        smap = {s.sample_id: s for s in b.samples}
        return _dc_replace(
            b,
            triplets=tuple(
                t for t in b.triplets
                if smap[t.positive_sample_id].modality == "image"
                and smap[t.negative_sample_id].modality == "image"
            ),
        )

    ft0_bundle_a = _image_only_ft0_bundle(suite_a.bundle)
    ft0_bundle_b = _image_only_ft0_bundle(suite_b.bundle)

    if output_dir is None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            ft0_a = run_ft0_dry_run(ft0_bundle_a, ft0_config, ft0_auth, tmp_root / "run_a")
            ft0_b = run_ft0_dry_run(ft0_bundle_b, ft0_config, ft0_auth, tmp_root / "run_b")
    else:
        out_root = Path(output_dir)
        ft0_a = run_ft0_dry_run(ft0_bundle_a, ft0_config, ft0_auth, out_root / "run_a")
        ft0_b = run_ft0_dry_run(ft0_bundle_b, ft0_config, ft0_auth, out_root / "run_b")

    vectors_match = (
        set(suite_a.vectors_by_space) == set(suite_b.vectors_by_space)
        and all(
            set(suite_a.vectors_by_space[sp]) == set(suite_b.vectors_by_space[sp])
            and all(
                np.array_equal(
                    suite_a.vectors_by_space[sp][item_id],
                    suite_b.vectors_by_space[sp][item_id],
                )
                for item_id in suite_a.vectors_by_space[sp]
            )
            for sp in suite_a.vectors_by_space
        )
    )

    deterministic_digest_match = bool(
        suite_a.suite_digest == suite_b.suite_digest
        and val_a.dataset_digest == val_b.dataset_digest
        and val_a.split_digest == val_b.split_digest
        and b0_a.report_digest == b0_b.report_digest
        and b1_a.report_digest == b1_b.report_digest
        and r0_a.report_digest == r0_b.report_digest
        and ft0_a.receipt_digest == ft0_b.receipt_digest
        and vectors_match
    )

    smoke_ok = bool(
        ft0_a.synthetic_smoke_checks.get("loss_finite")
        and ft0_a.synthetic_smoke_checks.get("grad_norm_finite")
        and ft0_a.synthetic_smoke_checks.get("params_updated")
        and ft0_a.synthetic_smoke_checks.get("checkpoint_roundtrip_exact")
        and ft0_a.synthetic_smoke_checks.get("space_isolated")
        and not ft0_a.authorization_gate.authorized
    )

    valid = bool(
        val_a.valid
        and val_b.valid
        and deterministic_digest_match
        and smoke_ok
        and suite_a.bundle.synthetic_only
        and not suite_a.bundle.human_gold_accepted
    )

    return M2VerificationReceipt(
        valid=valid,
        seed=seed,
        deterministic_digest_match=deterministic_digest_match,
        suite_digest=suite_a.suite_digest,
        baseline_report_digest=b0_a.report_digest,
        b1_report_digest=b1_a.report_digest,
        ft0_dry_run_digest=ft0_a.receipt_digest,
        synthetic_only=True,
        execution_status="SYNTHETIC_ONLY",
    )


__all__ = [
    "DEFAULT_M2_SEED",
    "EMBEDDING_DIM",
    "M2SyntheticSuite",
    "M2VerificationReceipt",
    "build_m2_synthetic_fixture_suite",
    "verify_m2_synthetic_suite",
]
