"""Bounded offline Lane B MPS feasibility runner (Deliverables 5, 6, 7).

Module-level imports are strictly Python stdlib + NumPy + local eg2_research/gate1
modules. Zero user-home path literals; zero training/fine-tuning; zero network egress.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping, Sequence

import numpy as np

from eg2_research.baselines import (
    LexicalSidecarIndex,
    expand_query_variants,
    rrf_fuse,
)
from eg2_research.contracts import (
    ConceptSpec,
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    RightsRecord,
    SampleRecord,
    validate_dataset_bundle,
)
from eg2_research.eg2_local_inference import (
    CeilingExceededError,
    EG2LocalInferenceClient,
    LaneBResourceGuard,
    build_lane_b_space_binding,
    enforce_offline_env,
    run_preflight_checks,
    verify_post_run_model_integrity,
)
from eg2_research.eval_harness import (
    RankedRow,
    compare_arms,
    evaluate_arm_rankings,
)
from eg2_research.lane_b_fixtures import (
    DEFAULT_LANE_B_SEED,
    LaneBFixtureManifest,
    SyntheticImageAsset,
    SyntheticVideoAsset,
    build_ordered_sequence_variants,
    decode_video_frames_by_pts,
    generate_lane_b_fixtures,
    load_rgb_image_array,
)
from eg2_research.provenance import (
    TemporalCoordinate,
    hash_ordered_frames,
    repeatability_summary,
    select_pts_grid,
)
from gate1.canonical_json import sha256_digest


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)))


def _rank_candidates(
    query_vec: np.ndarray,
    candidate_vecs: Mapping[str, np.ndarray],
    space_id: str,
) -> list[RankedRow]:
    scored = [
        (cid, _cosine(query_vec, cvec)) for cid, cvec in candidate_vecs.items()
    ]
    scored.sort(key=lambda item: (-item[1], item[0]))
    return [
        RankedRow(candidate_id=cid, rank=idx, score=score, space_id=space_id)
        for idx, (cid, score) in enumerate(scored, start=1)
    ]


def _synthetic_rights() -> RightsRecord:
    return RightsRecord(
        rights_cleared=True,
        training_cleared=False,
        cloud_transfer_cleared=False,
        minors_excluded=True,
        license_or_grant_ref="lane-b-synthetic-feasibility-v1",
        pii_redacted=True,
    )


def _build_eval_bundle(
    *,
    bundle_id: str,
    candidate_videos: Sequence[SyntheticVideoAsset],
    queries: Sequence[QuerySpec],
    target_concept_by_query: Mapping[str, str],
    exact_target_ids_by_query: Mapping[str, set[str]] | None = None,
) -> DatasetBundle:
    """Build a valid group-disjoint DatasetBundle with train/val anchors + test candidates."""
    rights = _synthetic_rights()
    dummy_temporal_tr = TemporalCoordinate(
        stream_index=0,
        timebase_num=1,
        timebase_den=30,
        start_pts=0,
        end_pts_exclusive=60,
        selected_frame_pts=(0, 15, 30, 45),
        allow_duplicate_pts=False,
        time_domain="SOURCE_PTS",
    )
    samples: list[SampleRecord] = [
        SampleRecord(
            sample_id="lb-anchor-train",
            source_id="lb-src-train",
            source_revision_sha256=sha256_digest({"split": "train", "bundle": bundle_id}),
            group_id="lb-grp-train",
            performer_group_id="lb-perf-train",
            session_id="lb-sess-train",
            derived_from_asset_id=None,
            modality="video",
            temporal=dummy_temporal_tr,
            rights=rights,
            synthetic_only=True,
        ),
        SampleRecord(
            sample_id="lb-anchor-val",
            source_id="lb-src-val",
            source_revision_sha256=sha256_digest({"split": "val", "bundle": bundle_id}),
            group_id="lb-grp-val",
            performer_group_id="lb-perf-val",
            session_id="lb-sess-val",
            derived_from_asset_id=None,
            modality="image",
            temporal=None,
            rights=rights,
            synthetic_only=True,
        ),
    ]
    split_map: dict[str, str] = {
        "lb-anchor-train": "train",
        "lb-anchor-val": "val",
    }

    concepts_map: dict[str, ConceptSpec] = {}
    for vid in candidate_videos:
        samples.append(
            SampleRecord(
                sample_id=vid.asset_id,
                source_id=f"src-{vid.asset_id}",
                source_revision_sha256=vid.source_sha256,
                group_id=f"grp-{vid.asset_id}",
                performer_group_id=f"perf-{vid.asset_id}",
                session_id=f"sess-{vid.asset_id}",
                derived_from_asset_id=None,
                modality="video",
                temporal=vid.temporal_coordinate,
                rights=rights,
                synthetic_only=True,
            )
        )
        split_map[vid.asset_id] = "test"
        if vid.concept_id not in concepts_map:
            concepts_map[vid.concept_id] = ConceptSpec(
                concept_id=vid.concept_id,
                canonical_fr=vid.concept_id,
                family="static_pose" if vid.motion_kind == "static_pose" else "dynamic_motion",
                en_description=vid.description,
                tr_aliases=(vid.concept_id,),
                required_visible_evidence=vid.description,
                hard_negatives=(),
            )

    judgments: list[JudgmentRecord] = []
    for q in queries:
        target_concept = target_concept_by_query[q.query_id]
        exact_targets = (exact_target_ids_by_query or {}).get(q.query_id)
        for vid in candidate_videos:
            if exact_targets is not None:
                if vid.asset_id in exact_targets:
                    rel_state, grade = "STRICT", 3
                elif vid.concept_id == target_concept:
                    rel_state, grade = "BROAD_ONLY", 1
                else:
                    rel_state, grade = "IRRELEVANT", 0
            else:
                if vid.concept_id == target_concept:
                    rel_state, grade = "STRICT", 3
                elif vid.concept_id == "barre_practice":
                    rel_state, grade = "BROAD_ONLY", 1
                else:
                    rel_state, grade = "IRRELEVANT", 0

            judgments.append(
                JudgmentRecord(
                    query_id=q.query_id,
                    sample_id=vid.asset_id,
                    reviewer_id="lane-b-synthetic-rubric-v1",
                    relevance_state=rel_state,
                    grade=grade,
                    evidence_class=None,
                    evidence_status="SYNTHETIC_FIXTURE",
                    rubric_version="v1",
                    synthetic_only=True,
                )
            )

    bundle = DatasetBundle(
        bundle_id=bundle_id,
        samples=tuple(samples),
        concepts=tuple(concepts_map.values()),
        queries=tuple(queries),
        judgments=tuple(judgments),
        triplets=(),
        split_by_sample_id=split_map,
        synthetic_only=True,
        human_gold_accepted=False,
    )
    report = validate_dataset_bundle(bundle, require_training_rights=False)
    if not report.valid:
        raise RuntimeError(f"INVALID_LANE_B_BUNDLE:{bundle_id}:{report.errors}")
    return bundle


def _decode_grid(vid: SyntheticVideoAsset, count: int, *, phase: int = 0) -> tuple[list[np.ndarray], tuple[int, ...], str]:
    all_pts = [int(r["pts"]) for r in vid.pts_manifest["frame_records"]]
    selected = tuple(select_pts_grid(all_pts, count, phase=phase))
    frames = decode_video_frames_by_pts(vid.file_path, vid.pts_manifest, selected)
    return frames, selected, hash_ordered_frames(frames)


def run_lane_b_pipeline(
    *,
    model_dir: Path | str,
    spike_src: Path | str | None,
    output_dir: Path | str,
    seed: int = DEFAULT_LANE_B_SEED,
    skip_fp32: bool = False,
    smoke_only: bool = False,
    require_mps: bool = True,
    require_packages: bool = True,
    model_override: Any = None,
    spike_module_override: Any = None,
) -> dict[str, Any]:
    """Execute bounded offline Lane B feasibility experiments with fail-closed resource guards."""
    enforce_offline_env()
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results_path = out_dir / "lane_b_results.json"

    guard = LaneBResourceGuard(out_dir)
    preflight = run_preflight_checks(
        model_dir=model_dir,
        output_dir=out_dir,
        spike_src=spike_src,
        require_mps=require_mps,
        require_packages=require_packages,
    )

    fixtures: LaneBFixtureManifest = generate_lane_b_fixtures(out_dir / "fixtures", seed=seed)
    guard.register_assets(fixtures.all_asset_ids())

    img_by_id: dict[str, SyntheticImageAsset] = {im.asset_id: im for im in fixtures.images}
    vid_by_id: dict[str, SyntheticVideoAsset] = {vd.asset_id: vd for vd in fixtures.videos}

    space_bf16_140 = build_lane_b_space_binding(
        arm_id="B0", dtype="bfloat16", vision_tokens_per_frame=140, add_timestamps=False
    )
    space_bf16_280 = build_lane_b_space_binding(
        arm_id="B0_280", dtype="bfloat16", vision_tokens_per_frame=280, add_timestamps=False
    )
    space_fp32_140 = build_lane_b_space_binding(
        arm_id="B0_fp32", dtype="float32", vision_tokens_per_frame=140, add_timestamps=False
    )

    client = EG2LocalInferenceClient(
        model_dir=model_dir,
        guard=guard,
        spike_src=spike_src,
        device="mps",
        dtype="bfloat16",
        receipts_path=out_dir / "inference_receipts.jsonl",
        model_override=model_override,
        spike_module_override=spike_module_override,
    )

    results: dict[str, Any] = {
        "status": "IN_PROGRESS",
        "seed": seed,
        "feasibility_only": True,
        "ballet_efficacy_claimed": False,
        "synthetic_only": True,
        "preflight_status": preflight["status"],
        "fixture_manifest_digest": fixtures.manifest_digest,
        "total_synthetic_assets": fixtures.total_assets,
        "space_bindings": {
            "bf16_140": space_bf16_140.space_id,
            "bf16_280": space_bf16_280.space_id,
            "fp32_140": space_fp32_140.space_id,
        },
        "experiments": {},
        "resource_ledger": guard.to_dict(),
    }

    def _flush_results() -> None:
        results["resource_ledger"] = guard.to_dict()
        tmp_path = results_path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp_path, results_path)
        guard.check_artifact_footprint()

    def _run_guarded(exp_key: str, fn: Any) -> bool:
        try:
            payload = fn()
            payload.setdefault("status", "OK")
            payload["feasibility_only"] = True
            payload["ballet_efficacy_claimed"] = False
            results["experiments"][exp_key] = payload
            _flush_results()
            return True
        except CeilingExceededError as exc:
            results["status"] = "CEILING_EXCEEDED"
            results["experiments"][exp_key] = {
                "status": "CEILING_EXCEEDED",
                "error_type": type(exc).__name__,
                "error": str(exc),
                "feasibility_only": True,
                "ballet_efficacy_claimed": False,
            }
            _flush_results()
            raise
        except Exception as exc:
            results["experiments"][exp_key] = {
                "status": "ERROR_PRESERVED",
                "error_type": type(exc).__name__,
                "error": str(exc),
                "feasibility_only": True,
                "ballet_efficacy_claimed": False,
            }
            _flush_results()
            return False

    client.load(dtype="bfloat16")

    cached_video_140: dict[str, np.ndarray] = {}
    cached_image_140: dict[str, np.ndarray] = {}
    repeat_img_bf16_vec: np.ndarray | None = None

    # 1. Compatibility Probe (5 inputs <= 6 ceiling)
    def _run_compat_probe() -> dict[str, Any]:
        vid = vid_by_id["vid_arabesque_studio_cfr"]
        frames, sel_pts, fhash = _decode_grid(vid, 8)
        im_arr = load_rgb_image_array(img_by_id["img_arabesque_studio"].file_path)

        t_res = client.encode_text_queries(
            ["arabesque"],
            asset_ids=["compat_txt_arabesque"],
            experiment_id="compatibility_probe",
            space_id=space_bf16_140.space_id,
        )[0]
        i_res = client.encode_images(
            [im_arr],
            asset_ids=["compat_img_arabesque"],
            source_sha256s=[img_by_id["img_arabesque_studio"].source_sha256],
            experiment_id="compatibility_probe",
            space_id=space_bf16_140.space_id,
        )[0]
        v140_res = client.encode_video(
            frames,
            asset_id="compat_vid_140",
            source_sha256=vid.source_sha256,
            temporal_coordinate=TemporalCoordinate(
                stream_index=vid.temporal_coordinate.stream_index,
                timebase_num=vid.temporal_coordinate.timebase_num,
                timebase_den=vid.temporal_coordinate.timebase_den,
                start_pts=vid.temporal_coordinate.start_pts,
                end_pts_exclusive=vid.temporal_coordinate.end_pts_exclusive,
                selected_frame_pts=sel_pts,
                allow_duplicate_pts=False,
                time_domain="SOURCE_PTS",
            ),
            frame_order_mode="forward",
            ordered_frames_sha256=fhash,
            experiment_id="compatibility_probe",
            space_id=space_bf16_140.space_id,
            token_budget=140,
            add_timestamps=False,
        )
        v280_res = client.encode_video(
            frames,
            asset_id="compat_vid_280",
            source_sha256=vid.source_sha256,
            temporal_coordinate=TemporalCoordinate(
                stream_index=vid.temporal_coordinate.stream_index,
                timebase_num=vid.temporal_coordinate.timebase_num,
                timebase_den=vid.temporal_coordinate.timebase_den,
                start_pts=vid.temporal_coordinate.start_pts,
                end_pts_exclusive=vid.temporal_coordinate.end_pts_exclusive,
                selected_frame_pts=sel_pts,
                allow_duplicate_pts=False,
                time_domain="SOURCE_PTS",
            ),
            frame_order_mode="forward",
            ordered_frames_sha256=fhash,
            experiment_id="compatibility_probe",
            space_id=space_bf16_280.space_id,
            token_budget=280,
            add_timestamps=False,
        )
        inter_res = client.encode_interleaved(
            [{"text": "bright studio <|image|>", "image": im_arr}],
            asset_ids=["compat_interleaved"],
            source_sha256s=[img_by_id["img_arabesque_studio"].source_sha256],
            experiment_id="compatibility_probe",
            space_id=space_bf16_140.space_id,
        )[0]

        for r in (t_res, i_res, v140_res, v280_res, inter_res):
            if not np.isfinite(r.vector).all() or float(np.linalg.norm(r.vector)) <= 0.0:
                raise RuntimeError(f"Non-finite or zero-norm vector in compatibility probe: {r.asset_id}")

        return {
            "status": "OK",
            "inputs_used": 5,
            "modalities_verified": ["text", "image", "video_140", "video_280", "interleaved_text_image"],
            "embedding_dim": t_res.embedding_dim,
            "video_140_tokens": v140_res.actual_input_token_count,
            "video_280_tokens": v280_res.actual_input_token_count,
        }

    compat_ok = _run_guarded("compatibility_probe", _run_compat_probe)
    if not compat_ok or smoke_only:
        client.release_model()
        results["post_run_model_integrity"] = verify_post_run_model_integrity(
            model_dir=model_dir,
            preflight_receipt_path=out_dir / "preflight_receipt.json",
        )
        results["status"] = "SMOKE_COMPLETE" if (compat_ok and smoke_only) else "COMPATIBILITY_PROBE_FAILED"
        _flush_results()
        return results

    # 2. Repeatability Control (BF16: 2 image + 2 video = 4 inputs)
    def _run_repeatability_bf16() -> dict[str, Any]:
        nonlocal repeat_img_bf16_vec
        im_asset = img_by_id["img_arabesque_studio"]
        im_arr = load_rgb_image_array(im_asset.file_path)
        im_res = client.encode_images(
            [im_arr, im_arr],
            asset_ids=[f"{im_asset.asset_id}_rep1", f"{im_asset.asset_id}_rep2"],
            source_sha256s=[im_asset.source_sha256, im_asset.source_sha256],
            experiment_id="repeatability_control",
            space_id=space_bf16_140.space_id,
        )
        repeat_img_bf16_vec = im_res[0].vector
        img_summary = repeatability_summary([im_res[0].vector, im_res[1].vector])

        vid = vid_by_id["vid_arabesque_studio_cfr"]
        frames, sel_pts, fhash = _decode_grid(vid, 16)
        t_coord = TemporalCoordinate(
            stream_index=vid.temporal_coordinate.stream_index,
            timebase_num=vid.temporal_coordinate.timebase_num,
            timebase_den=vid.temporal_coordinate.timebase_den,
            start_pts=vid.temporal_coordinate.start_pts,
            end_pts_exclusive=vid.temporal_coordinate.end_pts_exclusive,
            selected_frame_pts=sel_pts,
            allow_duplicate_pts=False,
            time_domain="SOURCE_PTS",
        )
        v_res1 = client.encode_video(
            frames,
            asset_id=f"{vid.asset_id}_rep1",
            source_sha256=vid.source_sha256,
            temporal_coordinate=t_coord,
            frame_order_mode="forward",
            ordered_frames_sha256=fhash,
            experiment_id="repeatability_control",
            space_id=space_bf16_140.space_id,
            token_budget=140,
        )
        v_res2 = client.encode_video(
            frames,
            asset_id=f"{vid.asset_id}_rep2",
            source_sha256=vid.source_sha256,
            temporal_coordinate=t_coord,
            frame_order_mode="forward",
            ordered_frames_sha256=fhash,
            experiment_id="repeatability_control",
            space_id=space_bf16_140.space_id,
            token_budget=140,
        )
        vid_summary = repeatability_summary([v_res1.vector, v_res2.vector])
        return {
            "status": "OK",
            "bf16_image_repeat": img_summary,
            "bf16_video_repeat": vid_summary,
            "bf16_within_tolerance_1e4": bool(
                (img_summary["max_cosine_distance"] or 0.0) <= 1e-4
                and (vid_summary["max_cosine_distance"] or 0.0) <= 1e-4
            ),
            "fp32_cross_precision": "PENDING_END_OF_RUN" if not skip_fp32 else "SKIPPED",
        }

    _run_guarded("repeatability_control", _run_repeatability_bf16)

    # Candidate pool for O05, O06, O09, O02/O04 (8 videos)
    pool_video_ids = (
        "vid_arabesque_studio_cfr",
        "vid_attitude_studio_cfr",
        "vid_retire_stage_cfr",
        "vid_plie_studio_cfr",
        "vid_ensemble_stage_cfr",
        "vid_motion_left_to_right",
        "vid_motion_rise",
        "vid_static_control",
    )
    pool_videos = [vid_by_id[vid_id] for vid_id in pool_video_ids]

    # 3. O05 — Image-to-Video Retrieval (8 candidate videos + 8 image queries = 16 inputs)
    def _run_o05() -> dict[str, Any]:
        for vid in pool_videos:
            frames, sel_pts, fhash = _decode_grid(vid, 16)
            res = client.encode_video(
                frames,
                asset_id=vid.asset_id,
                source_sha256=vid.source_sha256,
                temporal_coordinate=TemporalCoordinate(
                    stream_index=vid.temporal_coordinate.stream_index,
                    timebase_num=vid.temporal_coordinate.timebase_num,
                    timebase_den=vid.temporal_coordinate.timebase_den,
                    start_pts=vid.temporal_coordinate.start_pts,
                    end_pts_exclusive=vid.temporal_coordinate.end_pts_exclusive,
                    selected_frame_pts=sel_pts,
                    allow_duplicate_pts=False,
                    time_domain="SOURCE_PTS",
                ),
                frame_order_mode="forward",
                ordered_frames_sha256=fhash,
                experiment_id="O05_image_to_video",
                space_id=space_bf16_140.space_id,
                token_budget=140,
            )
            cached_video_140[vid.asset_id] = res.vector

        img_assets = list(fixtures.images)
        img_arrays = [load_rgb_image_array(im.file_path) for im in img_assets]
        img_results = client.encode_images(
            img_arrays,
            asset_ids=[im.asset_id for im in img_assets],
            source_sha256s=[im.source_sha256 for im in img_assets],
            experiment_id="O05_image_to_video",
            space_id=space_bf16_140.space_id,
        )
        for im, res in zip(img_assets, img_results):
            cached_image_140[im.asset_id] = res.vector

        eval_image_ids = (
            "img_arabesque_studio",
            "img_arabesque_stage",
            "img_attitude_studio",
            "img_retire_stage",
            "img_plie_studio",
            "img_ensemble_stage",
        )
        queries = [
            QuerySpec(
                query_id=f"o05_{iid}",
                text=img_by_id[iid].description,
                language="EN",
                concept_id=img_by_id[iid].concept_id,
                modality="video",
                judged_pool_complete=True,
                has_positive=True,
            )
            for iid in eval_image_ids
        ]
        target_concepts = {f"o05_{iid}": img_by_id[iid].concept_id for iid in eval_image_ids}
        bundle = _build_eval_bundle(
            bundle_id="lane_b_o05_image_to_video",
            candidate_videos=pool_videos,
            queries=queries,
            target_concept_by_query=target_concepts,
        )
        rankings = {
            f"o05_{iid}": _rank_candidates(
                cached_image_140[iid], cached_video_140, space_bf16_140.space_id
            )
            for iid in eval_image_ids
        }
        report = evaluate_arm_rankings(
            bundle,
            arm_id="O05_B0_image_to_video",
            space_id=space_bf16_140.space_id,
            query_space_id=space_bf16_140.space_id,
            rankings_by_query=rankings,
            split="test",
        )
        # Visual silhouette vs background separation check
        sim_same_pose_same_bg = _cosine(
            cached_image_140["img_arabesque_studio"], cached_video_140["vid_arabesque_studio_cfr"]
        )
        sim_diff_pose_same_bg = _cosine(
            cached_image_140["img_arabesque_studio"], cached_video_140["vid_attitude_studio_cfr"]
        )
        sim_same_pose_diff_bg = _cosine(
            cached_image_140["img_arabesque_stage"], cached_video_140["vid_arabesque_studio_cfr"]
        )
        return {
            "status": "OK",
            "metrics_strict": report.overall.strict.to_dict(),
            "metrics_broad": report.overall.broad_inclusive.to_dict(),
            "visual_vs_background_margins": {
                "arabesque_studio_vs_arabesque_studio_vid": sim_same_pose_same_bg,
                "arabesque_studio_vs_attitude_studio_vid": sim_diff_pose_same_bg,
                "arabesque_stage_vs_arabesque_studio_vid": sim_same_pose_diff_bg,
                "silhouette_over_bg_margin": sim_same_pose_diff_bg - sim_diff_pose_same_bg,
            },
            "report_digest": report.report_digest,
        }

    _run_guarded("O05_image_to_video", _run_o05)

    # 4. O06 — Video-to-Video Retrieval (6 held-out video queries reusing cached candidate videos)
    def _run_o06() -> dict[str, Any]:
        held_out_specs = (
            ("q_vid_arabesque_vfr", "vid_arabesque_stage_vfr", "arabesque", 0),
            ("q_vid_attitude_ntsc", "vid_attitude_stage_vfr", "attitude_derriere", 0),
            ("q_vid_retire_phase1", "vid_retire_stage_cfr", "retire", 1),
            ("q_vid_plie_phase1", "vid_plie_studio_cfr", "plie", 1),
            ("q_vid_rtl", "vid_motion_right_to_left", "motion_ltr", 0),
            ("q_vid_fall", "vid_motion_fall", "saute_rise", 0),
        )
        q_vecs: dict[str, np.ndarray] = {}
        queries: list[QuerySpec] = []
        target_concepts: dict[str, str] = {}
        for qid, vid_id, target_c, phase in held_out_specs:
            vid = vid_by_id[vid_id]
            frames, sel_pts, fhash = _decode_grid(vid, 16, phase=phase)
            res = client.encode_video(
                frames,
                asset_id=qid,
                source_sha256=vid.source_sha256,
                temporal_coordinate=TemporalCoordinate(
                    stream_index=vid.temporal_coordinate.stream_index,
                    timebase_num=vid.temporal_coordinate.timebase_num,
                    timebase_den=vid.temporal_coordinate.timebase_den,
                    start_pts=vid.temporal_coordinate.start_pts,
                    end_pts_exclusive=vid.temporal_coordinate.end_pts_exclusive,
                    selected_frame_pts=sel_pts,
                    allow_duplicate_pts=False,
                    time_domain="SOURCE_PTS",
                ),
                frame_order_mode="forward",
                ordered_frames_sha256=fhash,
                experiment_id="O06_video_to_video",
                space_id=space_bf16_140.space_id,
                token_budget=140,
            )
            q_vecs[qid] = res.vector
            queries.append(
                QuerySpec(
                    query_id=qid,
                    text=vid.description,
                    language="EN",
                    concept_id=target_c,
                    modality="video",
                    judged_pool_complete=True,
                    has_positive=True,
                )
            )
            target_concepts[qid] = target_c

        bundle = _build_eval_bundle(
            bundle_id="lane_b_o06_video_to_video",
            candidate_videos=pool_videos,
            queries=queries,
            target_concept_by_query=target_concepts,
        )
        rankings = {
            q.query_id: _rank_candidates(q_vecs[q.query_id], cached_video_140, space_bf16_140.space_id)
            for q in queries
        }
        report = evaluate_arm_rankings(
            bundle,
            arm_id="O06_B0_video_to_video",
            space_id=space_bf16_140.space_id,
            query_space_id=space_bf16_140.space_id,
            rankings_by_query=rankings,
            split="test",
        )
        return {
            "status": "OK",
            "reused_cached_candidate_videos": len(cached_video_140),
            "metrics_strict": report.overall.strict.to_dict(),
            "metrics_broad": report.overall.broad_inclusive.to_dict(),
            "report_digest": report.report_digest,
        }

    _run_guarded("O06_video_to_video", _run_o06)

    # 5. O09 — Interleaved Text+Image Query vs Independent Arms (4 arms)
    def _run_o09() -> dict[str, Any]:
        # Include vid_arabesque_stage_vfr in O09 candidate pool so studio vs stage separation is testable!
        o09_pool_ids = tuple(pool_video_ids) + ("vid_arabesque_stage_vfr",)
        if "vid_arabesque_stage_vfr" not in cached_video_140:
            v_stage = vid_by_id["vid_arabesque_stage_vfr"]
            frames, sel_pts, fhash = _decode_grid(v_stage, 16)
            res = client.encode_video(
                frames,
                asset_id=v_stage.asset_id,
                source_sha256=v_stage.source_sha256,
                temporal_coordinate=TemporalCoordinate(
                    stream_index=v_stage.temporal_coordinate.stream_index,
                    timebase_num=v_stage.temporal_coordinate.timebase_num,
                    timebase_den=v_stage.temporal_coordinate.timebase_den,
                    start_pts=v_stage.temporal_coordinate.start_pts,
                    end_pts_exclusive=v_stage.temporal_coordinate.end_pts_exclusive,
                    selected_frame_pts=sel_pts,
                    allow_duplicate_pts=False,
                    time_domain="SOURCE_PTS",
                ),
                frame_order_mode="forward",
                ordered_frames_sha256=fhash,
                experiment_id="O09_interleaved_query",
                space_id=space_bf16_140.space_id,
                token_budget=140,
            )
            cached_video_140[v_stage.asset_id] = res.vector

        o09_pool_videos = [vid_by_id[vid_id] for vid_id in o09_pool_ids]
        o09_pool_vecs = {vid_id: cached_video_140[vid_id] for vid_id in o09_pool_ids}

        compound_specs = (
            ("o09_q1", "dark stage background", "img_arabesque_studio", "arabesque", {"vid_arabesque_stage_vfr"}),
            ("o09_q2", "bright studio background", "img_arabesque_stage", "arabesque", {"vid_arabesque_studio_cfr"}),
            ("o09_q3", "bright studio floor", "img_attitude_studio", "attitude_derriere", {"vid_attitude_studio_cfr"}),
            ("o09_q4", "dark stage spotlight", "img_retire_stage", "retire", {"vid_retire_stage_cfr"}),
            ("o09_q5", "bright studio wide stance", "img_plie_studio", "plie", {"vid_plie_studio_cfr"}),
            ("o09_q6", "two figures ensemble on dark stage", "img_ensemble_stage", "barre_practice", {"vid_ensemble_stage_cfr"}),
        )

        text_vecs = client.encode_text_queries(
            [c[1] for c in compound_specs],
            asset_ids=[f"{c[0]}_txt" for c in compound_specs],
            experiment_id="O09_interleaved_query",
            space_id=space_bf16_140.space_id,
            prompt_name="Retrieval-query",
        )
        img_vecs = client.encode_images(
            [load_rgb_image_array(img_by_id[c[2]].file_path) for c in compound_specs],
            asset_ids=[f"{c[0]}_img" for c in compound_specs],
            source_sha256s=[img_by_id[c[2]].source_sha256 for c in compound_specs],
            experiment_id="O09_interleaved_query",
            space_id=space_bf16_140.space_id,
        )
        inter_vecs = client.encode_interleaved(
            [
                {
                    "text": f"{c[1]} <|image|>",
                    "image": load_rgb_image_array(img_by_id[c[2]].file_path),
                }
                for c in compound_specs
            ],
            asset_ids=[f"{c[0]}_inter" for c in compound_specs],
            source_sha256s=[img_by_id[c[2]].source_sha256 for c in compound_specs],
            experiment_id="O09_interleaved_query",
            space_id=space_bf16_140.space_id,
            prompt_name=None,
        )

        queries = [
            QuerySpec(
                query_id=c[0],
                text=c[1],
                language="EN",
                concept_id=c[3],
                modality="both",
                judged_pool_complete=True,
                has_positive=True,
            )
            for c in compound_specs
        ]
        bundle = _build_eval_bundle(
            bundle_id="lane_b_o09_interleaved",
            candidate_videos=o09_pool_videos,
            queries=queries,
            target_concept_by_query={c[0]: c[3] for c in compound_specs},
            exact_target_ids_by_query={c[0]: c[4] for c in compound_specs},
        )

        arm_rankings: dict[str, dict[str, list[RankedRow]]] = {
            "text_only": {},
            "image_only": {},
            "rrf_text_image": {},
            "interleaved_eg2": {},
        }
        modality_dominance: list[dict[str, Any]] = []
        for idx, c in enumerate(compound_specs):
            qid = c[0]
            t_rows = _rank_candidates(text_vecs[idx].vector, o09_pool_vecs, space_bf16_140.space_id)
            i_rows = _rank_candidates(img_vecs[idx].vector, o09_pool_vecs, space_bf16_140.space_id)
            in_rows = _rank_candidates(inter_vecs[idx].vector, o09_pool_vecs, space_bf16_140.space_id)
            fused = rrf_fuse(
                {
                    "text_only": [r.candidate_id for r in t_rows],
                    "image_only": [r.candidate_id for r in i_rows],
                },
                k=60,
                top_k=len(o09_pool_vecs),
            )
            arm_rankings["text_only"][qid] = t_rows
            arm_rankings["image_only"][qid] = i_rows
            arm_rankings["rrf_text_image"][qid] = [
                RankedRow(
                    candidate_id=fc.candidate_id,
                    rank=fc.rank,
                    score=fc.rrf_score,
                    space_id=space_bf16_140.space_id,
                )
                for fc in fused
            ]
            arm_rankings["interleaved_eg2"][qid] = in_rows
            modality_dominance.append(
                {
                    "query_id": qid,
                    "cos_interleaved_to_text": _cosine(inter_vecs[idx].vector, text_vecs[idx].vector),
                    "cos_interleaved_to_image": _cosine(inter_vecs[idx].vector, img_vecs[idx].vector),
                    "top1_text": t_rows[0].candidate_id,
                    "top1_image": i_rows[0].candidate_id,
                    "top1_rrf": arm_rankings["rrf_text_image"][qid][0].candidate_id,
                    "top1_interleaved": in_rows[0].candidate_id,
                }
            )

        reports = {
            arm_name: evaluate_arm_rankings(
                bundle,
                arm_id=arm_name,
                space_id=space_bf16_140.space_id,
                query_space_id=space_bf16_140.space_id,
                rankings_by_query=r_map,
                split="test",
            )
            for arm_name, r_map in arm_rankings.items()
        }
        return {
            "status": "OK",
            "prompt_names": {
                "text_only": "Retrieval-query",
                "image_only": None,
                "interleaved_eg2": None,
            },
            "arms": {
                arm_name: {
                    "strict": rep.overall.strict.to_dict(),
                    "broad_inclusive": rep.overall.broad_inclusive.to_dict(),
                    "report_digest": rep.report_digest,
                }
                for arm_name, rep in reports.items()
            },
            "comparisons": {
                "interleaved_vs_text_only": compare_arms(reports["text_only"], reports["interleaved_eg2"]).to_dict(),
                "interleaved_vs_image_only": compare_arms(reports["image_only"], reports["interleaved_eg2"]).to_dict(),
                "interleaved_vs_rrf": compare_arms(reports["rrf_text_image"], reports["interleaved_eg2"]).to_dict(),
            },
            "modality_dominance": modality_dominance,
        }

    _run_guarded("O09_interleaved_query", _run_o09)

    # 6. O10 / O12 — Ordered Frame Sensitivity, Temporal Sampling & Processor Budget
    def _run_o10_o12() -> dict[str, Any]:
        directional_pairs = (
            ("vid_motion_left_to_right", "vid_motion_right_to_left",
             "object moving left to right across studio", "object moving right to left across studio"),
            ("vid_motion_rise", "vid_motion_fall",
             "figure rising upward from crouch to apex", "figure falling downward from apex to crouch"),
            ("vid_motion_extend", "vid_motion_retract",
             "limb extending from bent knee to straight horizontal line", "limb retracting from straight line to bent knee"),
        )
        order_sensitivity: list[dict[str, Any]] = []
        directional_discrimination: list[dict[str, Any]] = []

        static_vid = vid_by_id["vid_static_control"]
        st_frames, st_pts, st_hash = _decode_grid(static_vid, 16)
        static_res = client.encode_video(
            st_frames,
            asset_id="o10_static_control_16f",
            source_sha256=static_vid.source_sha256,
            temporal_coordinate=TemporalCoordinate(
                stream_index=static_vid.temporal_coordinate.stream_index,
                timebase_num=static_vid.temporal_coordinate.timebase_num,
                timebase_den=static_vid.temporal_coordinate.timebase_den,
                start_pts=static_vid.temporal_coordinate.start_pts,
                end_pts_exclusive=static_vid.temporal_coordinate.end_pts_exclusive,
                selected_frame_pts=st_pts,
                allow_duplicate_pts=False,
                time_domain="SOURCE_PTS",
            ),
            frame_order_mode="static",
            ordered_frames_sha256=st_hash,
            experiment_id="O10_O12_temporal_and_budget",
            space_id=space_bf16_140.space_id,
            token_budget=140,
        )

        for fwd_id, rev_id, txt_fwd, txt_rev in directional_pairs:
            f_vid = vid_by_id[fwd_id]
            r_vid = vid_by_id[rev_id]
            base_frames, base_pts, _ = _decode_grid(f_vid, 16)
            variants = build_ordered_sequence_variants(base_frames, base_pts, seed=seed)

            v_vecs: dict[str, np.ndarray] = {}
            for mode in ("forward", "reversed", "shuffled"):
                var = variants[mode]
                res = client.encode_video(
                    var["frames"],
                    asset_id=f"{fwd_id}_{mode}",
                    source_sha256=f_vid.source_sha256,
                    temporal_coordinate=TemporalCoordinate(
                        stream_index=f_vid.temporal_coordinate.stream_index,
                        timebase_num=f_vid.temporal_coordinate.timebase_num,
                        timebase_den=f_vid.temporal_coordinate.timebase_den,
                        start_pts=f_vid.temporal_coordinate.start_pts,
                        end_pts_exclusive=f_vid.temporal_coordinate.end_pts_exclusive,
                        selected_frame_pts=base_pts,
                        allow_duplicate_pts=False,
                        time_domain="SOURCE_PTS",
                    ),
                    frame_order_mode=mode,
                    ordered_frames_sha256=var["ordered_frames_sha256"],
                    experiment_id="O10_O12_temporal_and_budget",
                    space_id=space_bf16_140.space_id,
                    token_budget=140,
                )
                v_vecs[mode] = res.vector

            rev_frames, rev_pts, rev_hash = _decode_grid(r_vid, 16)
            rev_clip_res = client.encode_video(
                rev_frames,
                asset_id=f"{rev_id}_clip",
                source_sha256=r_vid.source_sha256,
                temporal_coordinate=TemporalCoordinate(
                    stream_index=r_vid.temporal_coordinate.stream_index,
                    timebase_num=r_vid.temporal_coordinate.timebase_num,
                    timebase_den=r_vid.temporal_coordinate.timebase_den,
                    start_pts=r_vid.temporal_coordinate.start_pts,
                    end_pts_exclusive=r_vid.temporal_coordinate.end_pts_exclusive,
                    selected_frame_pts=rev_pts,
                    allow_duplicate_pts=False,
                    time_domain="SOURCE_PTS",
                ),
                frame_order_mode="forward",
                ordered_frames_sha256=rev_hash,
                experiment_id="O10_O12_temporal_and_budget",
                space_id=space_bf16_140.space_id,
                token_budget=140,
            )
            txt_vecs = client.encode_text_queries(
                [txt_fwd, txt_rev],
                asset_ids=[f"{fwd_id}_txt_fwd", f"{fwd_id}_txt_rev"],
                experiment_id="O10_O12_temporal_and_budget",
                space_id=space_bf16_140.space_id,
            )

            cos_fwd_rev = _cosine(v_vecs["forward"], v_vecs["reversed"])
            cos_fwd_shuf = _cosine(v_vecs["forward"], v_vecs["shuffled"])
            cos_rev_shuf = _cosine(v_vecs["reversed"], v_vecs["shuffled"])
            order_sensitivity.append(
                {
                    "asset_id": fwd_id,
                    "identical_frame_multiset": (
                        variants["forward"]["frame_hash_multiset"]
                        == variants["reversed"]["frame_hash_multiset"]
                        == variants["shuffled"]["frame_hash_multiset"]
                    ),
                    "distinct_ordered_hashes": len(
                        {
                            variants["forward"]["ordered_frames_sha256"],
                            variants["reversed"]["ordered_frames_sha256"],
                            variants["shuffled"]["ordered_frames_sha256"],
                        }
                    ) == 3,
                    "cosine_forward_vs_reversed": cos_fwd_rev,
                    "cosine_distance_forward_vs_reversed": 1.0 - cos_fwd_rev,
                    "cosine_distance_forward_vs_shuffled": 1.0 - cos_fwd_shuf,
                    "cosine_distance_reversed_vs_shuffled": 1.0 - cos_rev_shuf,
                }
            )
            s_tf_cf = _cosine(txt_vecs[0].vector, v_vecs["forward"])
            s_tf_cr = _cosine(txt_vecs[0].vector, v_vecs["reversed"])
            s_tf_cstatic = _cosine(txt_vecs[0].vector, static_res.vector)
            s_tr_crev = _cosine(txt_vecs[1].vector, rev_clip_res.vector)
            s_tr_cfwd = _cosine(txt_vecs[1].vector, v_vecs["forward"])
            directional_discrimination.append(
                {
                    "pair": f"{fwd_id}_vs_{rev_id}",
                    "text_fwd_score_fwd_seq": s_tf_cf,
                    "text_fwd_score_rev_seq": s_tf_cr,
                    "text_fwd_score_static": s_tf_cstatic,
                    "text_fwd_prefers_fwd_over_rev": bool(s_tf_cf > s_tf_cr),
                    "text_rev_score_rev_clip": s_tr_crev,
                    "text_rev_score_fwd_clip": s_tr_cfwd,
                    "text_rev_prefers_rev_over_fwd": bool(s_tr_crev > s_tr_cfwd),
                }
            )

        # Temporal frame-count / stride ablation (8, 16, 32 frames, plus stride=2 phase=1)
        sampling_ablation: list[dict[str, Any]] = []
        for vid_id in ("vid_motion_left_to_right", "vid_motion_rise"):
            vid = vid_by_id[vid_id]
            all_pts = [int(r["pts"]) for r in vid.pts_manifest["frame_records"]]
            per_cfg: dict[str, Any] = {}
            for cfg_label, n_f, ph in (("8f_p0", 8, 0), ("16f_p0", 16, 0), ("16f_p1", 16, 1), ("32f_p0", 32, 0)):
                sel_pts = tuple(select_pts_grid(all_pts, n_f, phase=ph))
                frames = decode_video_frames_by_pts(vid.file_path, vid.pts_manifest, sel_pts)
                res = client.encode_video(
                    frames,
                    asset_id=f"{vid_id}_{cfg_label}",
                    source_sha256=vid.source_sha256,
                    temporal_coordinate=TemporalCoordinate(
                        stream_index=vid.temporal_coordinate.stream_index,
                        timebase_num=vid.temporal_coordinate.timebase_num,
                        timebase_den=vid.temporal_coordinate.timebase_den,
                        start_pts=vid.temporal_coordinate.start_pts,
                        end_pts_exclusive=vid.temporal_coordinate.end_pts_exclusive,
                        selected_frame_pts=sel_pts,
                        allow_duplicate_pts=False,
                        time_domain="SOURCE_PTS",
                    ),
                    frame_order_mode="forward",
                    ordered_frames_sha256=hash_ordered_frames(frames),
                    experiment_id="O10_O12_temporal_and_budget",
                    space_id=space_bf16_140.space_id,
                    token_budget=140,
                )
                per_cfg[cfg_label] = {
                    "frame_count": len(frames),
                    "retained_frame_count": res.processor_retained_frame_count,
                    "actual_input_token_count": res.actual_input_token_count,
                    "wall_clock_seconds": res.wall_clock_seconds,
                }
            sampling_ablation.append({"asset_id": vid_id, "configs": per_cfg})

        # Processor budget 140 vs 280 tokens
        budget_ablation: list[dict[str, Any]] = []
        for vid_id in ("vid_motion_left_to_right", "vid_motion_rise"):
            vid = vid_by_id[vid_id]
            frames, sel_pts, fhash = _decode_grid(vid, 16)
            variants = build_ordered_sequence_variants(frames, sel_pts, seed=seed)
            for mode in ("forward", "reversed"):
                var = variants[mode]
                t_coord = TemporalCoordinate(
                    stream_index=vid.temporal_coordinate.stream_index,
                    timebase_num=vid.temporal_coordinate.timebase_num,
                    timebase_den=vid.temporal_coordinate.timebase_den,
                    start_pts=vid.temporal_coordinate.start_pts,
                    end_pts_exclusive=vid.temporal_coordinate.end_pts_exclusive,
                    selected_frame_pts=sel_pts,
                    allow_duplicate_pts=False,
                    time_domain="SOURCE_PTS",
                )
                r140 = client.encode_video(
                    var["frames"],
                    asset_id=f"{vid_id}_{mode}_b140",
                    source_sha256=vid.source_sha256,
                    temporal_coordinate=t_coord,
                    frame_order_mode=mode,
                    ordered_frames_sha256=var["ordered_frames_sha256"],
                    experiment_id="O10_O12_temporal_and_budget",
                    space_id=space_bf16_140.space_id,
                    token_budget=140,
                )
                r280 = client.encode_video(
                    var["frames"],
                    asset_id=f"{vid_id}_{mode}_b280",
                    source_sha256=vid.source_sha256,
                    temporal_coordinate=t_coord,
                    frame_order_mode=mode,
                    ordered_frames_sha256=var["ordered_frames_sha256"],
                    experiment_id="O10_O12_temporal_and_budget",
                    space_id=space_bf16_280.space_id,
                    token_budget=280,
                )
                budget_ablation.append(
                    {
                        "asset_id": vid_id,
                        "mode": mode,
                        "tokens_140": r140.actual_input_token_count,
                        "tokens_280": r280.actual_input_token_count,
                        "wall_140_s": r140.wall_clock_seconds,
                        "wall_280_s": r280.wall_clock_seconds,
                    }
                )

        # Optional add_timestamps=True vs False probe (gracefully preserved on processor error)
        timestamps_probe: dict[str, Any] = {}
        try:
            vid = vid_by_id["vid_motion_left_to_right"]
            frames, sel_pts, fhash = _decode_grid(vid, 8)
            r_ts = client.encode_video(
                frames,
                asset_id="o12_add_timestamps_true",
                source_sha256=vid.source_sha256,
                temporal_coordinate=TemporalCoordinate(
                    stream_index=vid.temporal_coordinate.stream_index,
                    timebase_num=vid.temporal_coordinate.timebase_num,
                    timebase_den=vid.temporal_coordinate.timebase_den,
                    start_pts=vid.temporal_coordinate.start_pts,
                    end_pts_exclusive=vid.temporal_coordinate.end_pts_exclusive,
                    selected_frame_pts=sel_pts,
                    allow_duplicate_pts=False,
                    time_domain="SOURCE_PTS",
                ),
                frame_order_mode="forward",
                ordered_frames_sha256=fhash,
                experiment_id="O10_O12_temporal_and_budget",
                space_id=space_bf16_140.space_id,
                token_budget=140,
                add_timestamps=True,
            )
            timestamps_probe = {
                "status": "OK",
                "actual_input_token_count": r_ts.actual_input_token_count,
                "retained_frame_count": r_ts.processor_retained_frame_count,
            }
        except CeilingExceededError:
            raise
        except Exception as exc:
            timestamps_probe = {
                "status": "ERROR_PRESERVED",
                "error_type": type(exc).__name__,
                "error": str(exc),
            }

        return {
            "status": "OK",
            "space_id_140": space_bf16_140.space_id,
            "space_id_280": space_bf16_280.space_id,
            "order_sensitivity": order_sensitivity,
            "directional_discrimination": directional_discrimination,
            "sampling_ablation": sampling_ablation,
            "budget_ablation": budget_ablation,
            "add_timestamps_probe": timestamps_probe,
        }

    _run_guarded("O10_O12_temporal_and_budget", _run_o10_o12)

    # 7. O02 / O04 — Terminology-Aware Query Expansion + FTS5 + RRF on Genuine EG2 Vectors
    def _run_o02_o04() -> dict[str, Any]:
        base_queries = (
            ("o02_q1", "arabesque", "FR", "arabesque"),
            ("o02_q2", "arabesk", "TR", "arabesque"),
            ("o02_q3", "atitüd", "TR", "attitude_derriere"),
            ("o02_q4", "pile", "TR", "plie"),
        )
        queries = [
            QuerySpec(
                query_id=qid,
                text=qtext,
                language=lang,  # type: ignore[arg-type]
                concept_id=cid,
                modality="video",
                judged_pool_complete=True,
                has_positive=True,
            )
            for qid, qtext, lang, cid in base_queries
        ]
        bundle = _build_eval_bundle(
            bundle_id="lane_b_o02_o04_hybrid",
            candidate_videos=pool_videos,
            queries=queries,
            target_concept_by_query={qid: cid for qid, _, _, cid in base_queries},
        )
        o02_pool_vecs = {vid.asset_id: cached_video_140[vid.asset_id] for vid in pool_videos}

        sidecar = LexicalSidecarIndex(":memory:")
        try:
            gen_id = f"gen-{space_bf16_140.space_id[:12]}"
            for vid in pool_videos:
                sidecar.add_document(vid.asset_id, gen_id, f"{vid.concept_id} {vid.description}")

            b0_rankings: dict[str, list[RankedRow]] = {}
            b1_rankings: dict[str, list[RankedRow]] = {}
            expansions_summary: list[dict[str, Any]] = []

            for qid, qtext, _, _ in base_queries:
                expansion = expand_query_variants(qtext, max_variants=4)
                expansions_summary.append(
                    {
                        "query_id": qid,
                        "original": qtext,
                        "variants": list(expansion.variants),
                        "ambiguity_warnings": list(expansion.ambiguity_warnings),
                        "vector_averaging_enabled": expansion.vector_averaging_enabled,
                    }
                )
                v_results = client.encode_text_queries(
                    list(expansion.variants),
                    asset_ids=[f"{qid}_var_{i}" for i in range(len(expansion.variants))],
                    experiment_id="O02_O04_terminology_hybrid",
                    space_id=space_bf16_140.space_id,
                )
                b0_rows = _rank_candidates(v_results[0].vector, o02_pool_vecs, space_bf16_140.space_id)
                b0_rankings[qid] = b0_rows

                ranked_arms: dict[str, list[str]] = {}
                for idx, (variant_text, v_res) in enumerate(zip(expansion.variants, v_results)):
                    dense_rows = _rank_candidates(v_res.vector, o02_pool_vecs, space_bf16_140.space_id)
                    ranked_arms[f"dense_v{idx}"] = [r.candidate_id for r in dense_rows]
                    lex_hits = sidecar.search(variant_text, generation_id=gen_id, top_k=len(o02_pool_vecs))
                    if lex_hits:
                        ranked_arms[f"lex_v{idx}"] = [h.candidate_id for h in lex_hits]

                fused = rrf_fuse(ranked_arms, k=60, top_k=len(o02_pool_vecs))
                fused_ids = {fc.candidate_id for fc in fused}
                b1_rows = [
                    RankedRow(
                        candidate_id=fc.candidate_id,
                        rank=fc.rank,
                        score=fc.rrf_score,
                        space_id=space_bf16_140.space_id,
                    )
                    for fc in fused
                ]
                next_rank = len(b1_rows) + 1
                for r in b0_rows:
                    if r.candidate_id not in fused_ids:
                        b1_rows.append(
                            RankedRow(
                                candidate_id=r.candidate_id,
                                rank=next_rank,
                                score=0.0,
                                space_id=space_bf16_140.space_id,
                            )
                        )
                        next_rank += 1
                b1_rankings[qid] = b1_rows
        finally:
            sidecar.close()

        b0_rep = evaluate_arm_rankings(
            bundle,
            arm_id="B0",
            space_id=space_bf16_140.space_id,
            query_space_id=space_bf16_140.space_id,
            rankings_by_query=b0_rankings,
            split="test",
        )
        b1_rep = evaluate_arm_rankings(
            bundle,
            arm_id="B1",
            space_id=space_bf16_140.space_id,
            query_space_id=space_bf16_140.space_id,
            rankings_by_query=b1_rankings,
            split="test",
        )
        cmp_rep = compare_arms(b0_rep, b1_rep)
        return {
            "status": "OK",
            "expansions": expansions_summary,
            "b0_strict": b0_rep.overall.strict.to_dict(),
            "b1_strict": b1_rep.overall.strict.to_dict(),
            "comparison": cmp_rep.to_dict(),
        }

    _run_guarded("O02_O04_terminology_hybrid", _run_o02_o04)

    # 8. Release BF16 MPS memory before optional FP32 cross-precision reload
    client.release_model()

    if not skip_fp32 and repeat_img_bf16_vec is not None and (guard.max_encoded_inputs - guard.encoded_inputs_used) >= 1:
        def _run_fp32_check() -> dict[str, Any]:
            client.load(dtype="float32")
            im_asset = img_by_id["img_arabesque_studio"]
            im_arr = load_rgb_image_array(im_asset.file_path)
            fp32_res = client.encode_images(
                [im_arr],
                asset_ids=[f"{im_asset.asset_id}_fp32"],
                source_sha256s=[im_asset.source_sha256],
                experiment_id="repeatability_fp32_control",
                space_id=space_fp32_140.space_id,
            )[0]
            cross_summary = repeatability_summary([repeat_img_bf16_vec, fp32_res.vector])
            client.release_model()
            return {
                "status": "OK",
                "bf16_vs_fp32_summary": cross_summary,
                "within_tolerance_5e3": bool((cross_summary["max_cosine_distance"] or 0.0) <= 5e-3),
            }

        try:
            fp32_payload = _run_fp32_check()
        except CeilingExceededError:
            raise
        except Exception as exc:
            fp32_payload = {
                "status": "ERROR_PRESERVED",
                "error_type": type(exc).__name__,
                "error": str(exc),
            }
            client.release_model()
        if "repeatability_control" in results["experiments"]:
            results["experiments"]["repeatability_control"]["fp32_cross_precision"] = fp32_payload
            _flush_results()

    results["post_run_model_integrity"] = verify_post_run_model_integrity(
        model_dir=model_dir,
        preflight_receipt_path=out_dir / "preflight_receipt.json",
    )
    results["status"] = "LANE_B_COMPLETE"
    _flush_results()
    return results


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run bounded offline Lane B MPS feasibility experiments."
    )
    parser.add_argument(
        "--model-dir",
        default=os.environ.get("EG2_MODEL_DIR", ""),
        help="Path to read-only local google/embeddinggemma-2 snapshot directory.",
    )
    parser.add_argument(
        "--spike-src",
        default=os.environ.get("VIP_SPIKE_SRC", ""),
        help="Path to read-only vip-embeddinggemma2-mediapipe-spike/src directory.",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs/eg2_research/lane_b",
        help="Output directory for receipts, fixtures, and resource_ledger.json.",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_LANE_B_SEED)
    parser.add_argument("--skip-fp32", action="store_true")
    parser.add_argument("--smoke-only", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if not args.model_dir:
        parser.error("--model-dir (or EG2_MODEL_DIR env var) is required")
    if not args.spike_src:
        parser.error("--spike-src (or VIP_SPIKE_SRC env var) is required")
    out = run_lane_b_pipeline(
        model_dir=Path(args.model_dir),
        spike_src=Path(args.spike_src),
        output_dir=Path(args.output_dir),
        seed=int(args.seed),
        skip_fp32=bool(args.skip_fp32),
        smoke_only=bool(args.smoke_only),
    )
    print(json.dumps({"status": out["status"], "resource_ledger": out["resource_ledger"]}, indent=2))
    return 0


__all__ = [
    "main",
    "run_lane_b_pipeline",
]


if __name__ == "__main__":
    raise SystemExit(main())
