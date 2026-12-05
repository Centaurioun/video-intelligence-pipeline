"""Bounded, serialized, strictly offline MPS runner for Probes P1 (O09) and P2 (O05/O11).

Module-level imports are strictly Python stdlib + NumPy + local pure-Python
eg2_research/gate1 modules. Zero user-home path literals; zero training/optimizer
steps; zero network egress; fail-closed on missing authorization or integrity checks.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from eg2_research.eg2_local_inference import (
    MAX_ARTIFACT_BYTES,
    EG2LocalInferenceClient,
    InferenceResult,
    LaneBResourceGuard,
    PreflightError,
    build_lane_b_space_binding,
    run_preflight_checks,
    verify_post_run_model_integrity,
)
from eg2_research.integration_candidates import (
    CalibratedFusionConfig,
    calibrated_late_fuse,
)
from eg2_research.probe_p1_p2_fixtures import (
    MEDIAPIPE_ACCURACY_NOTE,
    P1FixtureManifest,
    P2FixtureManifest,
    PROBE_P1_P2_SEED,
    build_and_freeze_p2_roi_manifest,
    crop_array_with_transform,
    decode_video_frames_by_pts,
    generate_p1_fixtures,
    generate_p2_fixtures,
    load_rgb_image_array,
    verify_roi_manifest_unchanged,
)
from eg2_research.provenance import hash_ordered_frames, repeatability_summary

P1_MAX_INPUTS: int = 36
P1_MAX_MPS_SECONDS: float = 120.0
P2_MAX_INPUTS: int = 32
P2_MAX_MPS_SECONDS: float = 120.0
COMBINED_MAX_INPUTS: int = 68
COMBINED_MAX_MPS_SECONDS: float = 240.0
COMBINED_MAX_ASSETS: int = 24
REPEATABILITY_COSINE_TOLERANCE: float = 1e-4


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    a64 = np.asarray(a, dtype=np.float64)
    b64 = np.asarray(b, dtype=np.float64)
    denom = float(np.linalg.norm(a64) * np.linalg.norm(b64))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a64, b64) / denom)


def _rank_scores(scores: Mapping[str, float]) -> list[dict[str, Any]]:
    ordered = sorted(scores.items(), key=lambda item: (-float(item[1]), item[0]))
    return [
        {"rank": idx, "candidate_id": cid, "score": round(float(sc), 6)}
        for idx, (cid, sc) in enumerate(ordered, start=1)
    ]


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp_path, path)


def _assert_option_c_authorization_and_offline_env(authorize_option_c: bool) -> dict[str, str]:
    if authorize_option_c is not True:
        raise PreflightError(
            "EXECUTION_NOT_AUTHORIZED: explicit --authorize-option-c flag is required"
        )
    hf_off = os.environ.get("HF_HUB_OFFLINE")
    tr_off = os.environ.get("TRANSFORMERS_OFFLINE")
    if hf_off != "1" or tr_off != "1":
        raise PreflightError(
            f"PREFLIGHT_OFFLINE_ENV_REQUIRED:HF_HUB_OFFLINE={hf_off!r},TRANSFORMERS_OFFLINE={tr_off!r}"
        )
    return {"HF_HUB_OFFLINE": hf_off, "TRANSFORMERS_OFFLINE": tr_off}


def _build_probe_guard(output_dir: Path) -> LaneBResourceGuard:
    return LaneBResourceGuard(
        output_dir,
        max_assets=COMBINED_MAX_ASSETS,
        max_encoded_inputs=COMBINED_MAX_INPUTS,
        max_mps_seconds=COMBINED_MAX_MPS_SECONDS,
        max_artifact_bytes=MAX_ARTIFACT_BYTES,
        phase_input_caps={"P1": P1_MAX_INPUTS, "P2": P2_MAX_INPUTS},
        phase_mps_caps={"P1": P1_MAX_MPS_SECONDS, "P2": P2_MAX_MPS_SECONDS},
    )


def _compact_token_record(res: InferenceResult, *, extra: Mapping[str, Any] | None = None) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "experiment_id": res.experiment_id,
        "asset_id": res.asset_id,
        "modality": res.modality,
        "prompt_name": res.processor_options.get("prompt_name"),
        "resolved_prompt_text": res.resolved_prompt_text,
        "input_ids_sha256": res.input_ids_sha256,
        "input_ids": res.input_ids,
        "actual_input_token_count": res.actual_input_token_count,
        "image_soft_token_count": res.image_soft_token_count,
        "text_token_count": res.text_token_count,
        "non_special_text_token_count": res.non_special_text_token_count,
        "input_tensor_shapes": res.input_tensor_shapes,
        "pre_norm_l2": round(res.pre_norm_l2, 6),
        "space_id": res.space_id,
        "wall_clock_seconds": res.wall_clock_seconds,
    }
    if extra:
        rec.update(extra)
    return rec


def _execute_p1_phase(
    *,
    client: EG2LocalInferenceClient,
    guard: LaneBResourceGuard,
    out_dir: Path,
    seed: int,
    space_id: str,
) -> dict[str, Any]:
    p1_fixtures: P1FixtureManifest = generate_p1_fixtures(out_dir / "fixtures", seed=seed)
    guard.register_assets(p1_fixtures.all_asset_ids())

    img_by_id = {im.asset_id: im for im in p1_fixtures.images}
    vid_by_id = {vd.asset_id: vd for vd in p1_fixtures.videos}

    client.load(dtype="bfloat16", phase_id="P1")

    # 1. Encode 4 candidate 16f CFR videos (4 inputs)
    cand_results: dict[str, InferenceResult] = {}
    for vid_id, vid in vid_by_id.items():
        selected_pts = vid.temporal_coordinate.selected_frame_pts
        frames = decode_video_frames_by_pts(vid.file_path, vid.pts_manifest, selected_pts)
        ordered_sha = hash_ordered_frames(frames)
        cand_results[vid_id] = client.encode_video(
            frames,
            asset_id=vid.asset_id,
            source_sha256=vid.source_sha256,
            temporal_coordinate=vid.temporal_coordinate,
            frame_order_mode="forward",
            ordered_frames_sha256=ordered_sha,
            experiment_id="p1_candidates_16f_cfr",
            space_id=space_id,
            token_budget=140,
            add_timestamps=False,
            capture_processor_receipt=True,
            phase_id="P1",
        )
    cand_vecs = {cid: r.vector for cid, r in cand_results.items()}

    # Load base images
    img_arrays = {aid: load_rgb_image_array(im.file_path) for aid, im in img_by_id.items()}

    base_cases = (
        {
            "image_id": "p1_img_arabesque_studio",
            "descriptive_text": "bright studio background",
            "contradictory_text": "dark stage background",
            "original_scene_video_id": "p1_vid_arabesque_studio_cfr",
            "target_scene_video_id": "p1_vid_arabesque_stage_cfr",
        },
        {
            "image_id": "p1_img_arabesque_stage",
            "descriptive_text": "dark stage background",
            "contradictory_text": "bright studio background",
            "original_scene_video_id": "p1_vid_arabesque_stage_cfr",
            "target_scene_video_id": "p1_vid_arabesque_studio_cfr",
        },
    )
    unique_texts = ("bright studio background", "dark stage background")

    # 2. Documented 7 arms (20 inputs)
    # Arm 1: text_only_retrieval_query (2 inputs)
    arm1_res = client.encode_text_queries(
        list(unique_texts),
        asset_ids=["p1_a1_text_rq_bright_studio", "p1_a1_text_rq_dark_stage"],
        experiment_id="p1_arm1_text_only_retrieval_query",
        space_id=space_id,
        prompt_name="Retrieval-query",
        capture_processor_receipt=True,
        phase_id="P1",
    )
    text_rq_by_str = dict(zip(unique_texts, arm1_res))

    # Arm 2: text_only_no_prompt (2 inputs)
    arm2_res = client.encode_text_queries(
        list(unique_texts),
        asset_ids=["p1_a2_text_np_bright_studio", "p1_a2_text_np_dark_stage"],
        experiment_id="p1_arm2_text_only_no_prompt",
        space_id=space_id,
        prompt_name=None,
        capture_processor_receipt=True,
        phase_id="P1",
    )
    text_np_by_str = dict(zip(unique_texts, arm2_res))

    # Arm 3: image_only_no_prompt (2 inputs)
    arm3_img_ids = [case["image_id"] for case in base_cases]
    arm3_res = client.encode_images(
        [img_arrays[aid] for aid in arm3_img_ids],
        asset_ids=[f"p1_a3_{aid}" for aid in arm3_img_ids],
        source_sha256s=[img_by_id[aid].source_sha256 for aid in arm3_img_ids],
        experiment_id="p1_arm3_image_only_no_prompt",
        space_id=space_id,
        prompt_name=None,
        capture_processor_receipt=True,
        phase_id="P1",
    )
    image_only_by_id = dict(zip(arm3_img_ids, arm3_res))

    # Arm 7: interleaved_empty_text_ablation (2 inputs)
    arm7_res = client.encode_interleaved(
        [{"text": "<|image|>", "image": img_arrays[aid]} for aid in arm3_img_ids],
        asset_ids=[f"p1_a7_empty_{aid}" for aid in arm3_img_ids],
        source_sha256s=[img_by_id[aid].source_sha256 for aid in arm3_img_ids],
        experiment_id="p1_arm7_interleaved_empty_text_ablation",
        space_id=space_id,
        prompt_name=None,
        capture_processor_receipt=True,
        phase_id="P1",
    )
    empty_ablation_by_id = dict(zip(arm3_img_ids, arm7_res))

    def _run_interleaved_arm(
        arm_name: str,
        exp_id: str,
        *,
        template: str,
        prompt_name: str | None,
    ) -> dict[tuple[str, str], InferenceResult]:
        items: list[dict[str, Any]] = []
        a_ids: list[str] = []
        s_shas: list[str] = []
        keys: list[tuple[str, str]] = []
        for case in base_cases:
            img_id = case["image_id"]
            for cond in ("descriptive", "contradictory"):
                raw_txt = case[f"{cond}_text"]
                rendered_txt = template.format(text=raw_txt)
                items.append({"text": rendered_txt, "image": img_arrays[img_id]})
                a_ids.append(f"p1_{arm_name}_{img_id}_{cond}")
                s_shas.append(img_by_id[img_id].source_sha256)
                keys.append((img_id, cond))
        res_list = client.encode_interleaved(
            items,
            asset_ids=a_ids,
            source_sha256s=s_shas,
            experiment_id=exp_id,
            space_id=space_id,
            prompt_name=prompt_name,
            capture_processor_receipt=True,
            phase_id="P1",
        )
        return dict(zip(keys, res_list))

    # Arms 4, 5, 6 (4 inputs each = 12 inputs)
    arm4_map = _run_interleaved_arm(
        "interleaved_suffix_no_prompt",
        "p1_arm4_interleaved_suffix_no_prompt",
        template="{text} <|image|>",
        prompt_name=None,
    )
    arm5_map = _run_interleaved_arm(
        "interleaved_suffix_retrieval_query",
        "p1_arm5_interleaved_suffix_retrieval_query",
        template="{text} <|image|>",
        prompt_name="Retrieval-query",
    )
    arm6_map = _run_interleaved_arm(
        "interleaved_prefix_no_prompt",
        "p1_arm6_interleaved_prefix_no_prompt",
        template="<|image|> {text}",
        prompt_name=None,
    )

    # Auxiliary 8th control (4 inputs; reported separately from the 7 documented arms)
    arm8_map = _run_interleaved_arm(
        "interleaved_prefix_retrieval_query",
        "p1_arm8_aux_interleaved_prefix_retrieval_query",
        template="<|image|> {text}",
        prompt_name="Retrieval-query",
    )

    # 3. Repeatability controls (3 inputs)
    rep_text = client.encode_text_queries(
        ["bright studio background"],
        asset_ids=["p1_rep_text_rq_bright_studio"],
        experiment_id="p1_repeatability_controls",
        space_id=space_id,
        prompt_name="Retrieval-query",
        capture_processor_receipt=True,
        phase_id="P1",
    )[0]
    rep_image = client.encode_images(
        [img_arrays["p1_img_arabesque_studio"]],
        asset_ids=["p1_rep_image_only_studio"],
        source_sha256s=[img_by_id["p1_img_arabesque_studio"].source_sha256],
        experiment_id="p1_repeatability_controls",
        space_id=space_id,
        prompt_name=None,
        capture_processor_receipt=True,
        phase_id="P1",
    )[0]
    rep_interleaved = client.encode_interleaved(
        [
            {
                "text": "bright studio background <|image|>",
                "image": img_arrays["p1_img_arabesque_studio"],
            }
        ],
        asset_ids=["p1_rep_interleaved_suffix_rq"],
        source_sha256s=[img_by_id["p1_img_arabesque_studio"].source_sha256],
        experiment_id="p1_repeatability_controls",
        space_id=space_id,
        prompt_name="Retrieval-query",
        capture_processor_receipt=True,
        phase_id="P1",
    )[0]

    rep_text_sum = repeatability_summary([text_rq_by_str["bright studio background"].vector, rep_text.vector])
    rep_image_sum = repeatability_summary([image_only_by_id["p1_img_arabesque_studio"].vector, rep_image.vector])
    rep_int_sum = repeatability_summary(
        [arm5_map[("p1_img_arabesque_studio", "descriptive")].vector, rep_interleaved.vector]
    )
    max_noise_cos = max(
        float(rep_text_sum["max_cosine_distance"] or 0.0),
        float(rep_image_sum["max_cosine_distance"] or 0.0),
        float(rep_int_sum["max_cosine_distance"] or 0.0),
    )

    all_token_records: list[dict[str, Any]] = []
    for res in (
        list(cand_results.values())
        + arm1_res
        + arm2_res
        + arm3_res
        + list(arm4_map.values())
        + list(arm5_map.values())
        + list(arm6_map.values())
        + arm7_res
        + list(arm8_map.values())
        + [rep_text, rep_image, rep_interleaved]
    ):
        all_token_records.append(_compact_token_record(res))

    # Layer 1: Token Presence
    img_and_int_records = [
        r for r in all_token_records if r["modality"] in ("image", "interleaved_text_image")
    ]
    prompt_or_text_records = [
        r
        for r in all_token_records
        if r["modality"] in ("text", "interleaved_text_image")
        or r["prompt_name"] is not None
    ]
    token_presence = {
        "all_image_and_interleaved_have_280_soft_tokens": all(
            r["image_soft_token_count"] == 280 for r in img_and_int_records
        ),
        "all_prompt_or_text_have_positive_text_tokens": all(
            (r["text_token_count"] or 0) > 0 for r in prompt_or_text_records
        ),
        "distinct_input_ids_sha256_count": len(
            {r["input_ids_sha256"] for r in all_token_records if r["input_ids_sha256"]}
        ),
        "text_only_prompt_routing_differs": (
            arm1_res[0].input_ids_sha256 != arm2_res[0].input_ids_sha256
            and arm1_res[0].resolved_prompt_text is not None
            and arm2_res[0].resolved_prompt_text is None
        ),
        "records": all_token_records,
    }

    # Layer 2 & Layer 3 helpers
    interleaved_arms = (
        ("interleaved_suffix_no_prompt", False, arm4_map, None),
        ("interleaved_suffix_retrieval_query", False, arm5_map, "Retrieval-query"),
        ("interleaved_prefix_no_prompt", False, arm6_map, None),
        ("interleaved_prefix_retrieval_query", True, arm8_map, "Retrieval-query"),
    )

    embedding_sensitivity: dict[str, Any] = {}
    retrieval_constraint_satisfaction: dict[str, Any] = {
        "arms": {},
        "controls": {},
        "calibrated_late_fuse": {},
    }

    for arm_name, is_aux, arm_map, p_name in interleaved_arms:
        per_case_sens: list[dict[str, Any]] = []
        per_case_ret: list[dict[str, Any]] = []
        for case in base_cases:
            img_id = case["image_id"]
            img_vec = image_only_by_id[img_id].vector
            empty_vec = empty_ablation_by_id[img_id].vector
            desc_vec = arm_map[(img_id, "descriptive")].vector
            contra_vec = arm_map[(img_id, "contradictory")].vector
            cos_desc_vs_contra = _cosine(desc_vec, contra_vec)
            delta_desc_vs_contra = 1.0 - cos_desc_vs_contra

            for cond in ("descriptive", "contradictory"):
                raw_txt = case[f"{cond}_text"]
                res_obj = arm_map[(img_id, cond)]
                matching_txt_vec = (
                    text_rq_by_str[raw_txt].vector
                    if p_name == "Retrieval-query"
                    else text_np_by_str[raw_txt].vector
                )
                per_case_sens.append(
                    {
                        "image_id": img_id,
                        "condition": cond,
                        "text": raw_txt,
                        "cos_interleaved_vs_image_only": round(_cosine(res_obj.vector, img_vec), 6),
                        "cos_interleaved_vs_text_only": round(_cosine(res_obj.vector, matching_txt_vec), 6),
                        "cos_interleaved_vs_text_only_retrieval_query": round(
                            _cosine(res_obj.vector, text_rq_by_str[raw_txt].vector), 6
                        ),
                        "cos_interleaved_vs_text_only_no_prompt": round(
                            _cosine(res_obj.vector, text_np_by_str[raw_txt].vector), 6
                        ),
                        "cos_interleaved_vs_empty_text_ablation": round(_cosine(res_obj.vector, empty_vec), 6),
                        "cos_descriptive_vs_contradictory": round(cos_desc_vs_contra, 6),
                        "delta_cos_descriptive_vs_contradictory": round(delta_desc_vs_contra, 6),
                        "exceeds_repeatability_noise_floor": bool(delta_desc_vs_contra > max_noise_cos),
                    }
                )

            # Retrieval Constraint Satisfaction on contradictory query
            contra_scores = {cid: _cosine(contra_vec, cvec) for cid, cvec in cand_vecs.items()}
            ranked = _rank_scores(contra_scores)
            orig_id = case["original_scene_video_id"]
            tgt_id = case["target_scene_video_id"]
            per_case_ret.append(
                {
                    "image_id": img_id,
                    "contradictory_text": case["contradictory_text"],
                    "original_scene_video_id": orig_id,
                    "target_scene_video_id": tgt_id,
                    "target_minus_original_score": round(
                        contra_scores[tgt_id] - contra_scores[orig_id], 6
                    ),
                    "top1_candidate_id": ranked[0]["candidate_id"],
                    "target_is_top1": ranked[0]["candidate_id"] == tgt_id,
                    "rankings": ranked,
                }
            )

        embedding_sensitivity[arm_name] = {
            "is_auxiliary_control": is_aux,
            "comparisons": per_case_sens,
        }
        retrieval_constraint_satisfaction["arms"][arm_name] = {
            "is_auxiliary_control": is_aux,
            "contradictory_queries": per_case_ret,
        }

    # Single-modality & calibrated_late_fuse baselines on the same contradictory cases
    for case in base_cases:
        img_id = case["image_id"]
        orig_id = case["original_scene_video_id"]
        tgt_id = case["target_scene_video_id"]
        contra_txt = case["contradictory_text"]

        img_scores = {cid: _cosine(image_only_by_id[img_id].vector, cvec) for cid, cvec in cand_vecs.items()}
        txt_rq_scores = {cid: _cosine(text_rq_by_str[contra_txt].vector, cvec) for cid, cvec in cand_vecs.items()}
        txt_np_scores = {cid: _cosine(text_np_by_str[contra_txt].vector, cvec) for cid, cvec in cand_vecs.items()}

        img_ranked = _rank_scores(img_scores)
        txt_rq_ranked = _rank_scores(txt_rq_scores)
        txt_np_ranked = _rank_scores(txt_np_scores)

        retrieval_constraint_satisfaction["controls"][img_id] = {
            "image_only_no_prompt": {
                "target_minus_original_score": round(img_scores[tgt_id] - img_scores[orig_id], 6),
                "top1_candidate_id": img_ranked[0]["candidate_id"],
                "rankings": img_ranked,
            },
            "text_only_retrieval_query": {
                "target_minus_original_score": round(txt_rq_scores[tgt_id] - txt_rq_scores[orig_id], 6),
                "top1_candidate_id": txt_rq_ranked[0]["candidate_id"],
                "rankings": txt_rq_ranked,
            },
            "text_only_no_prompt": {
                "target_minus_original_score": round(txt_np_scores[tgt_id] - txt_np_scores[orig_id], 6),
                "top1_candidate_id": txt_np_ranked[0]["candidate_id"],
                "rankings": txt_np_ranked,
            },
        }

        comp_hits = calibrated_late_fuse(
            img_scores,
            txt_rq_scores,
            config=CalibratedFusionConfig(
                fusion_semantics="compensatory_weighted_ranking",
                strategy="linear_weighted",
                image_weight=0.5,
                text_weight=0.5,
            ),
        )
        conj_hits = calibrated_late_fuse(
            img_scores,
            txt_rq_scores,
            config=CalibratedFusionConfig(
                fusion_semantics="conjunctive_threshold_gated",
                strategy="linear_weighted",
                image_weight=0.5,
                text_weight=0.5,
                conjunctive_min_image_score=0.0,
                conjunctive_min_text_score=0.0,
                conjunctive_filter_mode="demote",
            ),
        )
        comp_scores = {h.candidate_id: h.fused_score for h in comp_hits}
        conj_scores = {h.candidate_id: h.fused_score for h in conj_hits}
        retrieval_constraint_satisfaction["calibrated_late_fuse"][img_id] = {
            "compensatory_weighted_ranking": {
                "target_minus_original_score": round(comp_scores[tgt_id] - comp_scores[orig_id], 6),
                "top1_candidate_id": comp_hits[0].candidate_id if comp_hits else None,
                "target_is_top1": bool(comp_hits and comp_hits[0].candidate_id == tgt_id),
                "hits": [
                    {
                        "rank": h.rank,
                        "candidate_id": h.candidate_id,
                        "fused_score": round(h.fused_score, 6),
                        "image_score": round(float(h.image_score or 0.0), 6),
                        "text_score": round(float(h.text_score or 0.0), 6),
                    }
                    for h in comp_hits
                ],
            },
            "conjunctive_threshold_gated": {
                "target_minus_original_score": round(conj_scores[tgt_id] - conj_scores[orig_id], 6),
                "top1_candidate_id": conj_hits[0].candidate_id if conj_hits else None,
                "target_is_top1": bool(conj_hits and conj_hits[0].candidate_id == tgt_id),
                "hits": [
                    {
                        "rank": h.rank,
                        "candidate_id": h.candidate_id,
                        "fused_score": round(h.fused_score, 6),
                        "conjunctive_satisfied": h.conjunctive_satisfied,
                    }
                    for h in conj_hits
                ],
            },
        }

    p1_payload = {
        "probe_id": "probe_p1_o09_prompt_and_tokenization",
        "opportunity_id": "O09",
        "status": "OK",
        "seed": seed,
        "synthetic_only": True,
        "space_id": space_id,
        "documented_arms_count": 7,
        "auxiliary_controls_count": 1,
        "p1_fixture_manifest_digest": p1_fixtures.manifest_digest,
        "repeatability_tolerance_cosine": REPEATABILITY_COSINE_TOLERANCE,
        "repeatability_controls": {
            "text_only_retrieval_query": rep_text_sum,
            "image_only_no_prompt": rep_image_sum,
            "interleaved_suffix_retrieval_query": rep_int_sum,
            "max_noise_cosine_distance": max_noise_cos,
            "within_predeclared_tolerance": bool(max_noise_cos <= REPEATABILITY_COSINE_TOLERANCE),
        },
        "token_presence": token_presence,
        "embedding_sensitivity": embedding_sensitivity,
        "retrieval_constraint_satisfaction": retrieval_constraint_satisfaction,
        "scoped_negative_result_rule": (
            "A negative result may reject the tested implementation and model configuration only; "
            "do not permanently reject the entire google/embeddinggemma-2 model capability based solely on this bounded synthetic probe."
        ),
        "resource_ledger": guard.to_dict(),
    }
    _write_json_atomic(out_dir / "p1_o09_results.json", p1_payload)
    guard.check_artifact_footprint()
    return p1_payload


def _execute_p2_phase(
    *,
    client: EG2LocalInferenceClient,
    guard: LaneBResourceGuard,
    out_dir: Path,
    seed: int,
    space_id: str,
) -> dict[str, Any]:
    p2_fixtures: P2FixtureManifest = generate_p2_fixtures(out_dir / "fixtures", seed=seed)
    guard.register_assets(p2_fixtures.all_asset_ids())

    # Freeze and hash blinded ROI manifest BEFORE client.load() or any encoding/scoring
    roi_manifest_path = out_dir / "roi_manifest.json"
    roi_manifest, roi_manifest_sha256 = build_and_freeze_p2_roi_manifest(
        p2_fixtures, roi_manifest_path
    )

    client.load(dtype="bfloat16", phase_id="P2")

    img_by_id = {im.asset_id: im for im in p2_fixtures.images}
    vid_by_id = {vd.asset_id: vd for vd in p2_fixtures.videos}

    # Part A: Full-Frame 2x2 Color- & Container-Neutralized Cells (4 images + 6 videos = 10 inputs)
    full_img_arrays: dict[str, np.ndarray] = {
        aid: load_rgb_image_array(im.file_path) for aid, im in img_by_id.items()
    }
    ordered_img_ids = list(img_by_id.keys())
    full_img_results = client.encode_images(
        [full_img_arrays[aid] for aid in ordered_img_ids],
        asset_ids=ordered_img_ids,
        source_sha256s=[img_by_id[aid].source_sha256 for aid in ordered_img_ids],
        experiment_id="p2_part_a_full_frame_queries",
        space_id=space_id,
        prompt_name=None,
        capture_processor_receipt=True,
        phase_id="P2",
    )
    full_img_vecs = {aid: r.vector for aid, r in zip(ordered_img_ids, full_img_results)}

    decoded_vid_frames: dict[str, list[np.ndarray]] = {}
    full_vid_results: dict[str, InferenceResult] = {}
    for vid_id, vid in vid_by_id.items():
        selected_pts = vid.temporal_coordinate.selected_frame_pts
        frames = decode_video_frames_by_pts(vid.file_path, vid.pts_manifest, selected_pts)
        decoded_vid_frames[vid_id] = frames
        ordered_sha = hash_ordered_frames(frames)
        full_vid_results[vid_id] = client.encode_video(
            frames,
            asset_id=vid.asset_id,
            source_sha256=vid.source_sha256,
            temporal_coordinate=vid.temporal_coordinate,
            frame_order_mode="forward",
            ordered_frames_sha256=ordered_sha,
            experiment_id="p2_part_a_full_frame_videos",
            space_id=space_id,
            token_budget=140,
            add_timestamps=False,
            capture_processor_receipt=True,
            phase_id="P2",
        )
    full_vid_vecs = {vid_id: r.vector for vid_id, r in full_vid_results.items()}

    # Part B: Blinded Padded ROI (CropTransform, padding_ratio=0.15) on IDENTICAL SOURCE_PTS arrays (10 inputs)
    roi_entries = roi_manifest["entries_by_asset"]
    roi_img_arrays = {
        aid: crop_array_with_transform(full_img_arrays[aid], roi_entries[aid][0])
        for aid in ordered_img_ids
    }
    roi_img_results = client.encode_images(
        [roi_img_arrays[aid] for aid in ordered_img_ids],
        asset_ids=[f"{aid}__roi" for aid in ordered_img_ids],
        source_sha256s=[img_by_id[aid].source_sha256 for aid in ordered_img_ids],
        experiment_id="p2_part_b_roi_queries",
        space_id=space_id,
        prompt_name=None,
        capture_processor_receipt=True,
        phase_id="P2",
    )
    roi_img_vecs = {aid: r.vector for aid, r in zip(ordered_img_ids, roi_img_results)}

    cfr_vid_ids = [vid_id for vid_id, vid in vid_by_id.items() if vid.container_mode == "cfr_30_mp4"]
    roi_vid_results: dict[str, InferenceResult] = {}
    roi_vid_frames_by_id: dict[str, list[np.ndarray]] = {}
    for vid_id in cfr_vid_ids:
        vid = vid_by_id[vid_id]
        src_frames = decoded_vid_frames[vid_id]
        frame_entries = roi_entries[vid_id]
        if len(frame_entries) != len(src_frames):
            raise RuntimeError(
                f"ROI_FRAME_COUNT_MISMATCH:{vid_id}:{len(frame_entries)}!={len(src_frames)}"
            )
        cropped_frames: list[np.ndarray] = []
        for frame, pts, rec in zip(
            src_frames, vid.temporal_coordinate.selected_frame_pts, frame_entries
        ):
            if int(rec["source_frame_pts"]) != int(pts):
                raise RuntimeError(f"ROI_PTS_MISMATCH:{vid_id}:{rec['source_frame_pts']}!={pts}")
            cropped_frames.append(crop_array_with_transform(frame, rec))
        roi_vid_frames_by_id[vid_id] = cropped_frames
        roi_ordered_sha = hash_ordered_frames(cropped_frames)
        roi_vid_results[vid_id] = client.encode_video(
            cropped_frames,
            asset_id=f"{vid_id}__roi",
            source_sha256=vid.source_sha256,
            temporal_coordinate=vid.temporal_coordinate,
            frame_order_mode="forward",
            ordered_frames_sha256=roi_ordered_sha,
            experiment_id="p2_part_b_roi_videos",
            space_id=space_id,
            token_budget=140,
            add_timestamps=False,
            capture_processor_receipt=True,
            phase_id="P2",
        )
    roi_vid_vecs = {vid_id: r.vector for vid_id, r in roi_vid_results.items()}

    # 2 Repeatability controls (1 ROI image repeat + 1 ROI video repeat)
    rep_roi_img = client.encode_images(
        [roi_img_arrays["p2_img_arabesque_studio"]],
        asset_ids=["p2_rep_roi_img_arabesque_studio"],
        source_sha256s=[img_by_id["p2_img_arabesque_studio"].source_sha256],
        experiment_id="p2_repeatability_controls",
        space_id=space_id,
        prompt_name=None,
        capture_processor_receipt=True,
        phase_id="P2",
    )[0]
    rep_roi_vid_id = "p2_vid_arabesque_studio_cfr"
    rep_roi_vid = client.encode_video(
        roi_vid_frames_by_id[rep_roi_vid_id],
        asset_id="p2_rep_roi_vid_arabesque_studio_cfr",
        source_sha256=vid_by_id[rep_roi_vid_id].source_sha256,
        temporal_coordinate=vid_by_id[rep_roi_vid_id].temporal_coordinate,
        frame_order_mode="forward",
        ordered_frames_sha256=hash_ordered_frames(roi_vid_frames_by_id[rep_roi_vid_id]),
        experiment_id="p2_repeatability_controls",
        space_id=space_id,
        token_budget=140,
        add_timestamps=False,
        capture_processor_receipt=True,
        phase_id="P2",
    )

    verified_roi_sha = verify_roi_manifest_unchanged(roi_manifest_path, roi_manifest_sha256)

    # Matched-query 2x2 metrics (strictly per fixed query q, never cross-query subtraction)
    def _matched_2x2(
        q_vecs: Mapping[str, np.ndarray],
        c_vecs: Mapping[str, np.ndarray],
    ) -> dict[str, Any]:
        per_query: dict[str, Any] = {}
        for q_id, q_vec in q_vecs.items():
            q_im = img_by_id[q_id]
            cfr_scores = {cid: _cosine(q_vec, c_vecs[cid]) for cid in cfr_vid_ids}
            ranked = _rank_scores(cfr_scores)
            same_pose_same_bg = next(
                cid
                for cid in cfr_vid_ids
                if vid_by_id[cid].concept_id == q_im.concept_id
                and vid_by_id[cid].background_id == q_im.background_id
            )
            same_pose_diff_bg = next(
                cid
                for cid in cfr_vid_ids
                if vid_by_id[cid].concept_id == q_im.concept_id
                and vid_by_id[cid].background_id != q_im.background_id
            )
            diff_pose_same_bg = next(
                cid
                for cid in cfr_vid_ids
                if vid_by_id[cid].concept_id != q_im.concept_id
                and vid_by_id[cid].background_id == q_im.background_id
            )
            diff_pose_diff_bg = next(
                cid
                for cid in cfr_vid_ids
                if vid_by_id[cid].concept_id != q_im.concept_id
                and vid_by_id[cid].background_id != q_im.background_id
            )
            s_spsb = cfr_scores[same_pose_same_bg]
            s_spdb = cfr_scores[same_pose_diff_bg]
            s_dpsb = cfr_scores[diff_pose_same_bg]
            s_dpdb = cfr_scores[diff_pose_diff_bg]
            per_query[q_id] = {
                "query_concept_id": q_im.concept_id,
                "query_background_id": q_im.background_id,
                "cells": {
                    "same_pose_same_bg": {"candidate_id": same_pose_same_bg, "score": round(s_spsb, 6)},
                    "same_pose_diff_bg": {"candidate_id": same_pose_diff_bg, "score": round(s_spdb, 6)},
                    "diff_pose_same_bg": {"candidate_id": diff_pose_same_bg, "score": round(s_dpsb, 6)},
                    "diff_pose_diff_bg": {"candidate_id": diff_pose_diff_bg, "score": round(s_dpdb, 6)},
                },
                "matched_query_same_pose_diff_bg_minus_diff_pose_same_bg": round(s_spdb - s_dpsb, 6),
                "matched_query_color_neutralized_margin": round(s_spsb - max(s_dpsb, s_dpdb), 6),
                "matched_query_pose_over_bg_worst_case_margin": round(
                    min(s_spsb, s_spdb) - max(s_dpsb, s_dpdb), 6
                ),
                "top1_candidate_id": ranked[0]["candidate_id"],
                "rankings": ranked,
            }
        return per_query

    full_2x2 = _matched_2x2(full_img_vecs, full_vid_vecs)
    roi_2x2 = _matched_2x2(roi_img_vecs, roi_vid_vecs)

    # Container CFR vs VFR delta on identical source frame pixels
    container_pairs = (
        ("arabesque_stage", "p2_vid_arabesque_stage_cfr", "p2_vid_arabesque_stage_vfr"),
        ("attitude_stage", "p2_vid_attitude_stage_cfr", "p2_vid_attitude_stage_vfr"),
    )
    container_cfr_vs_vfr: dict[str, Any] = {
        "candidate_pair_similarity": {},
        "per_query_deltas": {},
    }
    for label, cfr_id, vfr_id in container_pairs:
        cfr_v = full_vid_vecs[cfr_id]
        vfr_v = full_vid_vecs[vfr_id]
        container_cfr_vs_vfr["candidate_pair_similarity"][label] = {
            "cfr_id": cfr_id,
            "vfr_id": vfr_id,
            "identical_source_frames_sha256": (
                vid_by_id[cfr_id].source_frames_sha256 == vid_by_id[vfr_id].source_frames_sha256
            ),
            "cos_cfr_vs_vfr": round(_cosine(cfr_v, vfr_v), 6),
            "l2_cfr_vs_vfr": round(float(np.linalg.norm(cfr_v - vfr_v)), 6),
        }
    for q_id, q_vec in full_img_vecs.items():
        q_deltas: dict[str, Any] = {}
        for label, cfr_id, vfr_id in container_pairs:
            cos_cfr = _cosine(q_vec, full_vid_vecs[cfr_id])
            cos_vfr = _cosine(q_vec, full_vid_vecs[vfr_id])
            q_deltas[label] = {
                "cos_cfr": round(cos_cfr, 6),
                "cos_vfr": round(cos_vfr, 6),
                "cfr_minus_vfr_delta": round(cos_cfr - cos_vfr, 6),
            }
        container_cfr_vs_vfr["per_query_deltas"][q_id] = q_deltas

    # Blinded ROI vs Full-Frame comparison
    paired_shifts: list[dict[str, Any]] = []
    rank_overlaps: dict[str, Any] = {}
    for q_id in ordered_img_ids:
        full_ranks = [r["candidate_id"] for r in full_2x2[q_id]["rankings"]]
        roi_ranks = [r["candidate_id"] for r in roi_2x2[q_id]["rankings"]]
        top2_overlap = len(set(full_ranks[:2]) & set(roi_ranks[:2])) / 2.0
        rank_overlaps[q_id] = {
            "full_frame_order": full_ranks,
            "roi_order": roi_ranks,
            "top1_match": full_ranks[0] == roi_ranks[0],
            "top2_overlap": top2_overlap,
            "exact_order_match": full_ranks == roi_ranks,
            "full_same_pose_diff_bg_minus_diff_pose_same_bg": full_2x2[q_id][
                "matched_query_same_pose_diff_bg_minus_diff_pose_same_bg"
            ],
            "roi_same_pose_diff_bg_minus_diff_pose_same_bg": roi_2x2[q_id][
                "matched_query_same_pose_diff_bg_minus_diff_pose_same_bg"
            ],
        }
        for cid in cfr_vid_ids:
            f_cos = _cosine(full_img_vecs[q_id], full_vid_vecs[cid])
            r_cos = _cosine(roi_img_vecs[q_id], roi_vid_vecs[cid])
            paired_shifts.append(
                {
                    "query_id": q_id,
                    "candidate_id": cid,
                    "full_frame_cos": round(f_cos, 6),
                    "roi_cos": round(r_cos, 6),
                    "roi_minus_full_frame_shift": round(r_cos - f_cos, 6),
                }
            )

    rep_roi_img_sum = repeatability_summary(
        [roi_img_vecs["p2_img_arabesque_studio"], rep_roi_img.vector]
    )
    rep_roi_vid_sum = repeatability_summary(
        [roi_vid_vecs[rep_roi_vid_id], rep_roi_vid.vector]
    )

    p2_payload = {
        "probe_id": "probe_p2_o05_matched_query_and_roi",
        "opportunity_id": "O05/O11",
        "status": "OK",
        "seed": seed,
        "synthetic_only": True,
        "space_id": space_id,
        "p2_fixture_manifest_digest": p2_fixtures.manifest_digest,
        "silhouette_rgb_neutralized": list(p2_fixtures.silhouette_rgb),
        "roi_manifest_sha256": verified_roi_sha,
        "roi_manifest_verified_unchanged_post_run": True,
        "mediapipe_detector_accuracy_tested": False,
        "mediapipe_accuracy_note": MEDIAPIPE_ACCURACY_NOTE,
        "performer_identity_established": False,
        "absence_claim_permitted": False,
        "repeatability_controls": {
            "roi_image": rep_roi_img_sum,
            "roi_video": rep_roi_vid_sum,
        },
        "matched_query_2x2_full_frame": full_2x2,
        "matched_query_2x2_padded_roi": roi_2x2,
        "matched_query_container_cfr_vs_vfr_delta": container_cfr_vs_vfr,
        "blinded_roi_vs_full_frame_paired_cosine_shift": {
            "pairs": paired_shifts,
            "mean_shift": round(
                float(np.mean([p["roi_minus_full_frame_shift"] for p in paired_shifts])), 6
            ),
            "max_abs_shift": round(
                float(np.max([abs(p["roi_minus_full_frame_shift"]) for p in paired_shifts])), 6
            ),
        },
        "blinded_roi_vs_full_frame_rank_overlap": rank_overlaps,
        "resource_ledger": guard.to_dict(),
    }
    _write_json_atomic(out_dir / "p2_o05_o11_results.json", p2_payload)
    guard.check_artifact_footprint()
    return p2_payload


def run_probes_p1_p2(
    *,
    phase: str,
    model_dir: Path | str,
    spike_src: Path | str | None,
    output_dir: Path | str,
    authorize_option_c: bool = False,
    seed: int = PROBE_P1_P2_SEED,
    require_mps: bool = True,
    require_packages: bool = True,
    model_override: Any = None,
    spike_module_override: Any = None,
) -> dict[str, Any]:
    """Execute Probe P1, Probe P2, or serialized P1->release_model->P2 offline."""
    if phase not in ("p1", "p2", "all"):
        raise ValueError(f"Unsupported phase: {phase!r} (expected 'p1', 'p2', or 'all')")
    _assert_option_c_authorization_and_offline_env(authorize_option_c)

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    guard = _build_probe_guard(out_dir)

    preflight = run_preflight_checks(
        model_dir=model_dir,
        output_dir=out_dir,
        spike_src=spike_src,
        require_mps=require_mps,
        require_packages=require_packages,
    )

    space_binding = build_lane_b_space_binding(
        arm_id="B0",
        dtype="bfloat16",
        vision_tokens_per_frame=140,
        add_timestamps=False,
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

    phase_outputs: dict[str, Any] = {}
    if phase in ("p1", "all"):
        phase_outputs["p1"] = _execute_p1_phase(
            client=client,
            guard=guard,
            out_dir=out_dir,
            seed=seed,
            space_id=space_binding.space_id,
        )
    if phase == "all":
        client.release_model()
    if phase in ("p2", "all"):
        phase_outputs["p2"] = _execute_p2_phase(
            client=client,
            guard=guard,
            out_dir=out_dir,
            seed=seed,
            space_id=space_binding.space_id,
        )

    client.release_model()
    post_run = verify_post_run_model_integrity(
        model_dir=model_dir,
        preflight_receipt_path=out_dir / "preflight_receipt.json",
    )
    guard.check_artifact_footprint()

    return {
        "status": "PROBES_P1_P2_PASS",
        "phase": phase,
        "preflight_status": preflight["status"],
        "snapshot_post_run": post_run,
        "space_id": space_binding.space_id,
        "phases": phase_outputs,
        "resource_ledger": guard.to_dict(),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m eg2_research.probe_p1_p2_runner",
        description="Strictly offline serialized LOCAL_MPS BF16 runner for Probes P1 and P2.",
    )
    parser.add_argument("--phase", choices=("p1", "p2", "all"), required=True)
    parser.add_argument("--model-dir", required=True, help="Local EmbeddingGemma 2 snapshot path.")
    parser.add_argument("--spike-src", default=None, help="Optional vip_embed_spike src path.")
    parser.add_argument("--output-dir", required=True, help="Gitignored output directory.")
    parser.add_argument("--seed", type=int, default=PROBE_P1_P2_SEED)
    parser.add_argument(
        "--authorize-option-c",
        action="store_true",
        help="Explicitly authorize bounded P1/P2 execution under Option C guardrails.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    summary = run_probes_p1_p2(
        phase=args.phase,
        model_dir=args.model_dir,
        spike_src=args.spike_src,
        output_dir=args.output_dir,
        authorize_option_c=bool(args.authorize_option_c),
        seed=int(args.seed),
    )
    print(
        json.dumps(
            {
                "status": summary["status"],
                "phase": summary["phase"],
                "snapshot_post_run": summary["snapshot_post_run"],
                "resource_ledger": summary["resource_ledger"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
