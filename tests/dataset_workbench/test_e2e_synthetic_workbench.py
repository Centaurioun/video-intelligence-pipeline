from __future__ import annotations

from contextlib import closing, redirect_stdout
import http.client
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import threading

import numpy as np
from PIL import Image, ImageDraw
import pytest

from dataset_workbench.blind_prompt import render_blind_prompt
from dataset_workbench.cli import main as workbench_cli
from dataset_workbench.consensus import compute_panel_consensus, consensus_config_for_preset
from dataset_workbench.contact_sheet import build_contact_sheet, build_session_permuted_sheets
from dataset_workbench.curation import generate_mnrl_candidates
from dataset_workbench.dedup import cluster_duplicates
from dataset_workbench.export_eg2 import ExportPreview, export_silver_bundle
from dataset_workbench.profiles import load_domain_profile
from dataset_workbench.queue import build_followup_and_audit_queue, record_human_adjudication
from dataset_workbench.review_ingest import import_review_response
from dataset_workbench.rules_engine import evaluate_anatomical_rules
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.server import create_workbench_server
from dataset_workbench.splitting import compute_source_aware_split
from dataset_workbench.stats import WorkbenchStats, compute_workbench_stats
from dataset_workbench.vault import ingest_folder, update_asset_rights
from eg2_research.contracts import (
    SPLIT_NAMES,
    ConceptSpec,
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    RightsRecord,
    SampleRecord,
    TripletRecord,
)
from eg2_research.eval_harness import (
    PredeclaredThresholds,
    RankedRow,
    compare_arms,
    evaluate_arm_rankings,
)

CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

SIDECAR_FILENAMES = (
    "silver_rights_ledger.json",
    "silver_dedup_clusters.json",
    "silver_contact_sheets.json",
    "silver_ai_sessions.jsonl",
    "silver_consensus_and_metrics.json",
    "silver_mediapipe_advisories.jsonl",
)


def _draw_distinct_synthetic_image(path: Path, seed_idx: int, *, size: tuple[int, int] = (320, 320), fmt: str = "PNG") -> None:
    rng = np.random.default_rng(10_000 + seed_idx)
    base = np.zeros((size[1], size[0], 3), dtype=np.uint8)
    bg_r = int((37 * seed_idx + 25) % 180)
    bg_g = int((59 * seed_idx + 45) % 180)
    bg_b = int((83 * seed_idx + 65) % 180)
    base[:, :] = (bg_r, bg_g, bg_b)
    # Add deterministic geometric patterns so pHash separates distinct groups clearly
    img = Image.fromarray(base, mode="RGB")
    draw = ImageDraw.Draw(img)
    for k in range(5):
        x0 = int(rng.integers(10, size[0] // 2))
        y0 = int(rng.integers(10, size[1] // 2))
        x1 = int(rng.integers(size[0] // 2, size[0] - 10))
        y1 = int(rng.integers(size[1] // 2, size[1] - 10))
        color = (
            int((bg_r + 60 + 33 * k) % 255),
            int((bg_g + 90 + 41 * k) % 255),
            int((bg_b + 120 + 53 * k) % 255),
        )
        if (seed_idx + k) % 2 == 0:
            draw.rectangle((x0, y0, x1, y1), fill=color, outline=(255, 255, 255))
        else:
            draw.ellipse((x0, y0, x1, y1), fill=color, outline=(10, 10, 10))
    img.save(path, format=fmt)


def _make_60_image_corpus(src_root: Path) -> dict[str, list[Path]]:
    """Create 60 deterministic synthetic images across 12 source groups (5 per group)."""
    src_root.mkdir(parents=True, exist_ok=True)
    by_group: dict[str, list[Path]] = {}
    for g_idx in range(12):
        g_name = f"group_{g_idx:02d}"
        g_dir = src_root / g_name
        g_dir.mkdir(parents=True, exist_ok=True)
        files: list[Path] = []
        for i_idx in range(5):
            global_idx = g_idx * 5 + i_idx
            if g_idx == 0 and i_idx == 1:
                # Exact pixel duplicate saved as JPEG with different name
                base_img = Image.open(files[0])
                p = g_dir / f"{g_name}_exact_copy.jpg"
                base_img.save(p, format="JPEG", quality=96)
            elif g_idx == 1 and i_idx == 1:
                # Near-duplicate (slight brightness/crop shift)
                base_img = Image.open(files[0])
                arr = np.asarray(base_img, dtype=np.int16)
                shifted = np.clip(arr + 4, 0, 255).astype(np.uint8)
                p = g_dir / f"{g_name}_near_dup.jpg"
                Image.fromarray(shifted, mode="RGB").save(p, format="JPEG", quality=92)
            elif i_idx == 2 and g_idx % 3 == 0:
                # .heic image routed through /usr/bin/sips seam
                p = g_dir / f"{g_name}_pose_{i_idx:02d}.heic"
                p.write_bytes(f"SYNTH_HEIC_{g_idx}_{i_idx}".encode("ascii"))
            elif i_idx % 2 == 1:
                p = g_dir / f"{g_name}_pose_{i_idx:02d}.jpg"
                _draw_distinct_synthetic_image(p, global_idx, fmt="JPEG")
            else:
                p = g_dir / f"{g_name}_pose_{i_idx:02d}.png"
                _draw_distinct_synthetic_image(p, global_idx, fmt="PNG")
            files.append(p)
        by_group[g_name] = files
    return by_group


def _install_sips_seam(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    captured: list[list[str]] = []

    def fake_run(cmd: list[str], **kwargs):
        captured.append(list(cmd))
        assert kwargs.get("shell") is False
        assert cmd[0] == "/usr/bin/sips"
        assert cmd[1:4] == ["-s", "format", "png"]
        src_path = Path(cmd[4])
        out_path = Path(cmd[cmd.index("--out") + 1])
        seed_val = sum(src_path.read_bytes()) % 997 + 500
        _draw_distinct_synthetic_image(out_path, seed_val, fmt="PNG")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr("dataset_workbench.media_io.subprocess.run", fake_run)
    return captured


def _extract_workbench_token(html_doc: str) -> str:
    match = re.search(r'<meta\s+name="workbench-token"\s+content="([^"]+)"', html_doc)
    assert match is not None
    return match.group(1)


def _http_raw(
    port: int,
    method: str,
    path: str,
    *,
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
) -> tuple[int, dict[str, str], bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request(method, path, body=body, headers=headers or {})
        resp = conn.getresponse()
        raw = resp.read()
        return resp.status, {k.lower(): v for k, v in resp.getheaders()}, raw
    finally:
        conn.close()


def test_60_image_e2e_pipeline_cli_stats_sidecars_mnrl_and_gold_firewall(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert "torch" not in sys.modules
    assert "transformers" not in sys.modules

    sips_calls = _install_sips_seam(monkeypatch)
    src_root = tmp_path / "corpus_60"
    _make_60_image_corpus(src_root)

    ws = tmp_path / "ws_60"
    assert workbench_cli(["init", "--workspace", str(ws), "--profile", "ballet_v2"]) == 0
    assert workbench_cli(["import", "--workspace", str(ws), "--folder", str(src_root)]) == 0
    assert len(sips_calls) == 4  # groups 0, 3, 6, 9 each had 1 .heic file

    # Run dedup CLI and verify 60 assets & preserved original group_ids
    buf = io.StringIO()
    with redirect_stdout(buf):
        assert workbench_cli(["dedup", "--workspace", str(ws)]) == 0
    dedup_receipt = json.loads(buf.getvalue())
    assert dedup_receipt["total_assets"] == 60
    assert dedup_receipt["duplicate_clusters"] >= 2

    profile = load_domain_profile("ballet_v2")
    with closing(open_workspace_db(ws)) as db:
        rows = db.execute(
            "SELECT asset_id, group_id, original_filename, dup_cluster_id FROM assets ORDER BY original_filename ASC"
        ).fetchall()
        assert len(rows) == 60
        distinct_groups = {str(r[1]) for r in rows}
        assert len(distinct_groups) == 12

        # Map assets by group index from original_filename (group_00 .. group_11)
        assets_by_group: dict[int, list[str]] = {i: [] for i in range(12)}
        for aid, _, fname, _ in rows:
            g_num = int(str(fname).split("_")[1])
            assets_by_group[g_num].append(str(aid))

        # Groups 0..2: eval_only + third_party_ai (NOT training_eligible)
        # Groups 3..11: eval_eligible + third_party_ai + training_eligible (with derived_artifact_cleared & retention_ref)
        for g_num, aids in assets_by_group.items():
            is_train = g_num >= 3
            for aid in aids:
                update_asset_rights(
                    db,
                    aid,
                    catalogue_eligible=True,
                    eval_eligible=True,
                    third_party_ai_processing_eligible=True,
                    training_eligible=is_train,
                    minors_excluded=True,
                    pii_redacted=True,
                    derived_artifact_cleared=is_train,
                    retention_deletion_ref="ret_e2e_60_v1" if is_train else None,
                    license_or_grant_ref="owner_synthetic_e2e_grant",
                )

        # Build 10 batches of 6-tile sheets across all 60 assets:
        # - Batches 0..7: 1+1 starter (1 openai_chatgpt + 1 google_gemini)
        # - Batches 8..9: 3+3 escalated (3 permuted openai_chatgpt + 3 permuted google_gemini)
        all_assets_ordered = [aid for g in range(12) for aid in sorted(assets_by_group[g])]
        assert len(all_assets_ordered) == 60

        conflict_asset = all_assets_ordered[0]
        rule_conflict_asset = all_assets_ordered[6]
        broad_only_asset = all_assets_ordered[18]
        easy_neg_asset = all_assets_ordered[24]
        unknown_asset = all_assets_ordered[30]

        for batch_idx in range(10):
            chunk = all_assets_ordered[batch_idx * 6 : (batch_idx + 1) * 6]
            if batch_idx < 8:
                sheet = build_contact_sheet(
                    db, ws, profile, asset_ids=chunk, grid_size=6,
                    presentation_seed=f"starter_b{batch_idx}", cell_size=192,
                )
                sessions_for_batch = [
                    (sheet, "openai_chatgpt", "gpt-5-mini-test", 0),
                    (sheet, "google_gemini", "gemini-2.5-test", 0),
                ]
            else:
                session_tags = [
                    "chatgpt_s1", "chatgpt_s2", "chatgpt_s3",
                    "gemini_s1", "gemini_s2", "gemini_s3",
                ]
                perm_sheets = build_session_permuted_sheets(
                    db, ws, profile, batch_asset_ids=chunk, grid_size=6,
                    session_ids=session_tags, cell_size=192,
                    presentation_seed=f"esc_b{batch_idx}",
                )
                sessions_for_batch = [
                    (
                        perm_sheets[idx],
                        "openai_chatgpt" if idx < 3 else "google_gemini",
                        "gpt-5-mini-test" if idx < 3 else "gemini-2.5-test",
                        idx % 3,
                    )
                    for idx in range(6)
                ]

            for sheet_obj, family, model_id, sess_rep in sessions_for_batch:
                prompt_pkt = render_blind_prompt(db, ws, profile, sheet_obj.sheet_id)
                tiles_payload = []
                for tile in sheet_obj.tiles:
                    aid = tile.asset_id
                    g_num = next(g for g, lst in assets_by_group.items() if aid in lst)
                    anat_obs: dict[str, str] = {"working_leg_knee_state": "visibly_straight"}
                    if aid == conflict_asset:
                        # Cross-family opposed conflict (STRICT vs IRRELEVANT)
                        concepts = {
                            "arabesque": "present_strict" if family == "openai_chatgpt" else "absent",
                            "plie": "absent",
                            "tendu": "absent",
                        }
                    elif aid == rule_conflict_asset:
                        # Rule conflict: arabesque claimed present_strict with visibly_bent working knee
                        anat_obs = {"working_leg_knee_state": "visibly_bent"}
                        concepts = {"arabesque": "present_strict", "plie": "absent", "tendu": "absent"}
                    elif aid == broad_only_asset:
                        concepts = {"arabesque": "present_broad_only", "plie": "absent", "tendu": "absent"}
                    elif aid == easy_neg_asset:
                        concepts = {
                            "arabesque": "absent",
                            "plie": "absent",
                            "tendu": "absent",
                            "danse_non_ballet": "present_strict",
                        }
                    elif aid == unknown_asset:
                        concepts = {"arabesque": "uncertain", "plie": "absent", "tendu": "absent"}
                    elif g_num % 3 == 0:
                        concepts = {"arabesque": "present_strict", "plie": "absent", "tendu": "absent"}
                    elif g_num % 3 == 1:
                        concepts = {"arabesque": "absent", "plie": "present_strict", "tendu": "absent"}
                    else:
                        concepts = {"arabesque": "absent", "plie": "absent", "tendu": "present_strict"}

                    tiles_payload.append(
                        {
                            "slot_id": tile.slot_id,
                            "image_observed": True,
                            "camera_angle": "profile_90",
                            "visibility_flags": ["clear_full_body"],
                            "anatomical_observations": anat_obs,
                            "concepts": concepts,
                            "abstention_reason": "NONE",
                            "brief_visual_evidence": f"synthetic batch {batch_idx} rep {sess_rep}",
                        }
                    )

                resp_obj = {
                    "schema_version": "ft1_silver_panel_response.v1",
                    "sheet_id": sheet_obj.sheet_id,
                    "profile_sha256": profile.profile_sha256,
                    "prompt_sha256": prompt_pkt.prompt_sha256,
                    "provider_family": family,
                    "observed_model_id": model_id,
                    "tiles": tiles_payload,
                }
                res = import_review_response(
                    db, ws, profile,
                    sheet_id=sheet_obj.sheet_id,
                    provider_family=family,
                    raw_text=json.dumps(resp_obj),
                    observed_model_id=model_id,
                )
                assert res.import_status == "COMMITTED"

        # Evaluate anatomical rules across all 60 assets (confirming rule_conflict_asset triggers RULE_CONFLICT)
        conflict_evals = evaluate_anatomical_rules(db, profile, rule_conflict_asset)
        assert any(ev.concept_id == "arabesque" and ev.rule_outcome == "RULE_CONFLICT" for ev in conflict_evals)
        for aid in all_assets_ordered:
            if aid != rule_conflict_asset:
                evaluate_anatomical_rules(db, profile, aid)

        # Verify consensus + 5-tier queue + 20% stratified random audit
        cfg = consensus_config_for_preset("adaptive_1x1_starter", audit_rate=0.20, min_audit_items=10)
        consensus_rep = compute_panel_consensus(db, profile, config=cfg)
        assert consensus_rep.human_gold_accepted is False
        assert any(
            c.asset_id == conflict_asset and c.concept_id == "arabesque"
            and "CRITICAL_CROSS_FAMILY_CONFLICT" in c.conflict_flags
            for c in consensus_rep.cells
        )

        q_report = build_followup_and_audit_queue(db, profile, audit_seed="e2e_60_audit", config=cfg)
        assert any(it.asset_id == conflict_asset and it.tier == 1 for it in q_report.items)
        assert any(it.asset_id == rule_conflict_asset and it.tier == 2 for it in q_report.items)
        assert len(q_report.audit_sample_keys) >= 10

        # Record human adjudications on audit items (agreeing with AI -> 0% error) + rule_conflict_asset
        for aud_aid, aud_cid in q_report.audit_sample_keys[:5]:
            cell = next(c for c in consensus_rep.cells if c.asset_id == aud_aid and c.concept_id == aud_cid)
            record_human_adjudication(
                db, asset_id=aud_aid, concept_id=aud_cid,
                relevance_state=cell.consensus_relevance,
                queue_origin="RANDOM_AUDIT", reviewer_id="owner_e2e", blind_mode=True,
                profile=profile,
            )
        record_human_adjudication(
            db, asset_id=rule_conflict_asset, concept_id="arabesque",
            relevance_state="IRRELEVANT", queue_origin="P2_RULE_CONFLICT",
            reviewer_id="owner_e2e", blind_mode=True, profile=profile,
        )

        # Compute 3-split + MNRL packed batches + WorkbenchStats
        split_assign = compute_source_aware_split(db, split_mode="three_split", seed="e2e_60_split")
        assert set(split_assign.split_by_sample_id.values()) == {"train", "val", "test"}
        # Eval-only groups (0, 1, 2) must NEVER land in train
        for g_idx in (0, 1, 2):
            for aid in assets_by_group[g_idx]:
                assert split_assign.split_by_sample_id[aid] in {"val", "test"}

        mnrl_plan = generate_mnrl_candidates(
            db, profile, split_assign, mnrl_batch_size=4, consensus_config=cfg, require_training_rights=True,
        )
        assert len(mnrl_plan.triplets) > 0
        assert 1 in mnrl_plan.packed_batches and 4 in mnrl_plan.packed_batches
        assert all(t.positive_sample_id != broad_only_asset for t in mnrl_plan.triplets)
        assert all(
            t.positive_sample_id != unknown_asset and t.negative_sample_id != unknown_asset
            for t in mnrl_plan.triplets
            if t.concept_id == "arabesque"
        )

        wb_stats = compute_workbench_stats(
            db, profile, split_assignment=split_assign, consensus_config=cfg, audit_seed="e2e_60_audit",
        )
        assert isinstance(wb_stats, WorkbenchStats)
        assert wb_stats.total_assets == 60
        assert wb_stats.unique_dup_clusters == len(set(split_assign.dup_cluster_by_sample_id.values()))
        assert wb_stats.rights_funnel["training_eligible"] == 45
        assert wb_stats.rights_funnel["eval_eligible"] == 60
        assert 0.0 < wb_stats.valid_coverage_rate <= 1.0
        assert wb_stats.rule_conflict_rate > 0.0
        assert wb_stats.power_assessment["observed_groups"] >= 10

        # Export full FT1-SILVER DatasetBundle + all 6 typed silver sidecars
        preview = export_silver_bundle(
            db, ws, profile,
            bundle_id="ft1-silver-e2e-60-v1",
            split_mode="three_split",
            synthetic_only=False,
            split_seed="e2e_60_split",
            mnrl_batch_size=4,
            consensus_config=cfg,
            audit_seed="e2e_60_audit",
        )
        assert isinstance(preview, ExportPreview)
        assert preview.validation_valid is True
        assert preview.human_gold_accepted is False
        assert sum(preview.split_counts.values()) == 60
        assert preview.triplet_count > 0

        bundle_dir = ws / "exports" / "eg2_bundles" / "ft1-silver-e2e-60-v1"
        assert bundle_dir.is_dir()
        assert (bundle_dir / "manifest.json").is_file()
        for sc_name in SIDECAR_FILENAMES:
            sc_path = bundle_dir / sc_name
            assert sc_path.is_file(), f"Missing silver sidecar: {sc_name}"
            if sc_name.endswith(".jsonl"):
                lines = [ln for ln in sc_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
                assert len(lines) >= 1
                for ln in lines:
                    json.loads(ln)
            else:
                doc = json.loads(sc_path.read_text(encoding="utf-8"))
                assert isinstance(doc, dict)

        # Verify eval_harness.compare_arms fails closed (accepted_efficacy_claim=False) due to human_gold_accepted=False
        bundle_json = json.loads((ws / preview.bundle_path).read_text(encoding="utf-8"))
        assert bundle_json["human_gold_accepted"] is False
        bundle_obj = DatasetBundle(
            bundle_id=bundle_json["bundle_id"],
            samples=tuple(
                SampleRecord(
                    sample_id=s["sample_id"],
                    source_id=s["source_id"],
                    source_revision_sha256=s["source_revision_sha256"],
                    group_id=s["group_id"],
                    performer_group_id=s["performer_group_id"],
                    session_id=s["session_id"],
                    derived_from_asset_id=s["derived_from_asset_id"],
                    modality="image",
                    temporal=None,
                    rights=RightsRecord(**s["rights"]),
                    synthetic_only=bool(s["synthetic_only"]),
                )
                for s in bundle_json["samples"]
            ),
            concepts=tuple(
                ConceptSpec(
                    concept_id=c["concept_id"],
                    canonical_fr=c["canonical_fr"],
                    family=c["family"],
                    en_description=c["en_description"],
                    tr_aliases=tuple(c["tr_aliases"]),
                    required_visible_evidence=c["required_visible_evidence"],
                    hard_negatives=tuple(c["hard_negatives"]),
                )
                for c in bundle_json["concepts"]
            ),
            queries=tuple(
                QuerySpec(
                    query_id=q["query_id"],
                    text=q["text"],
                    language=q["language"],
                    concept_id=q["concept_id"],
                    modality=q["modality"],
                    judged_pool_complete=bool(q["judged_pool_complete"]),
                    has_positive=q["has_positive"],
                )
                for q in bundle_json["queries"]
            ),
            judgments=tuple(
                JudgmentRecord(
                    query_id=j["query_id"],
                    sample_id=j["sample_id"],
                    reviewer_id=j["reviewer_id"],
                    relevance_state=j["relevance_state"],
                    grade=j["grade"],
                    evidence_class=j["evidence_class"],
                    evidence_status=j["evidence_status"],
                    rubric_version=j["rubric_version"],
                    synthetic_only=bool(j["synthetic_only"]),
                    uncertainty=j["uncertainty"],
                    adjudication_ref=j["adjudication_ref"],
                )
                for j in bundle_json["judgments"]
            ),
            triplets=tuple(TripletRecord(**t) for t in bundle_json["triplets"]),
            split_by_sample_id=bundle_json["split_by_sample_id"],
            synthetic_only=bool(bundle_json["synthetic_only"]),
            human_gold_accepted=bool(bundle_json["human_gold_accepted"]),
        )
        dup_axes = {
            "dup_cluster_id": {
                aid: dcid for aid, dcid in split_assign.dup_cluster_by_sample_id.items() if dcid
            }
        }
        test_samples = [s.sample_id for s in bundle_obj.samples if bundle_obj.split_by_sample_id[s.sample_id] == "test"]
        # Construct baseline (worst order) vs candidate (oracle STRICT-first order) rankings on test split
        base_rankings: dict[str, list[RankedRow]] = {}
        cand_rankings: dict[str, list[RankedRow]] = {}
        query_clusters = {q.query_id: f"qgrp_{idx}" for idx, q in enumerate(bundle_obj.queries)}
        for q in bundle_obj.queries:
            q_judg = {
                j.sample_id: j.relevance_state
                for j in bundle_obj.judgments
                if j.query_id == q.query_id and j.sample_id in set(test_samples)
            }
            ordered_cand = sorted(
                test_samples,
                key=lambda sid: (0 if q_judg.get(sid) == "STRICT" else (1 if q_judg.get(sid) == "BROAD_ONLY" else 2), sid),
            )
            ordered_base = list(reversed(ordered_cand))
            base_rankings[q.query_id] = [
                RankedRow(candidate_id=sid, rank=r + 1, score=1.0 / (r + 1), space_id="eg2_b1")
                for r, sid in enumerate(ordered_base)
            ]
            cand_rankings[q.query_id] = [
                RankedRow(candidate_id=sid, rank=r + 1, score=1.0 / (r + 1), space_id="eg2_ft1_silver")
                for r, sid in enumerate(ordered_cand)
            ]

        b1_rep = evaluate_arm_rankings(
            bundle_obj, arm_id="B1", space_id="eg2_b1", query_space_id="eg2_b1",
            rankings_by_query=base_rankings, split="test",
            query_group_ids=query_clusters, required_splits=SPLIT_NAMES, extra_group_axes=dup_axes,
        )
        ft1_rep = evaluate_arm_rankings(
            bundle_obj, arm_id="FT1-SILVER", space_id="eg2_ft1_silver", query_space_id="eg2_ft1_silver",
            rankings_by_query=cand_rankings, split="test",
            query_group_ids=query_clusters, required_splits=SPLIT_NAMES, extra_group_axes=dup_axes,
        )
        comp = compare_arms(
            b1_rep, ft1_rep,
            predeclared_thresholds=PredeclaredThresholds(
                min_strict_p_at_5_gain=0.05,
                max_broad_p_at_5_regression=0.05,
                owner_approved_ref="silver_firewall_test",
                require_powered_groups=False,
                require_complete_predicate_matrix=False,
            ),
        )
        assert comp.delta_p_at_5 > 0.05
        assert comp.predicate_results["primary_strict_p_at_5_gain"] is True
        assert comp.predicate_results["human_gold_accepted"] is False
        assert comp.accepted_efficacy_claim is False

    # Verify all Phase 1-3 CLI subcommands execute cleanly and return valid JSON
    cli_checks = [
        ["gallery", "--workspace", str(ws), "--query", "arabesk"],
        ["consensus", "--workspace", str(ws), "--panel-profile", "adaptive_1x1_starter"],
        ["rules", "--workspace", str(ws), "--mediapipe"],
        ["queue", "--workspace", str(ws), "--audit-seed", "cli_audit"],
        ["split", "--workspace", str(ws), "--split-mode", "three_split", "--seed", "cli_split"],
        ["mine-triplets", "--workspace", str(ws), "--batch-size", "4"],
        ["stats", "--workspace", str(ws)],
    ]
    for cmd_args in cli_checks:
        out_buf = io.StringIO()
        with redirect_stdout(out_buf):
            assert workbench_cli(cmd_args) == 0, f"CLI command failed: {cmd_args}"
        parsed = json.loads(out_buf.getvalue())
        assert isinstance(parsed, dict)

    assert "torch" not in sys.modules
    assert "transformers" not in sys.modules


def test_12_step_browser_api_and_headless_chrome_5_screen_screenshot(tmp_path: Path) -> None:
    src = tmp_path / "browser_src"
    src.mkdir()
    # 6 distinct images across 3 folders (3 source groups so 3-split succeeds!)
    for g in range(3):
        gdir = src / f"studio_{g}"
        gdir.mkdir()
        for i in range(2):
            _draw_distinct_synthetic_image(gdir / f"ballet_arabesque_{g}_{i}.png", g * 10 + i, fmt="PNG")

    ws = tmp_path / "ws_browser"
    assert workbench_cli(["init", "--workspace", str(ws), "--profile", "ballet_v2"]) == 0

    server = create_workbench_server(ws, host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base_host = f"127.0.0.1:{port}"
        st_idx, hdr_idx, raw_html = _http_raw(port, "GET", "/", headers={"Host": base_host})
        assert st_idx == 200
        token = _extract_workbench_token(raw_html.decode("utf-8"))

        def _api(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
            req_headers = {"Host": base_host, "X-Workbench-Token": token}
            raw_body: bytes | None = None
            if body is not None:
                raw_body = json.dumps(body).encode("utf-8")
                req_headers["Content-Type"] = "application/json"
                req_headers["Content-Length"] = str(len(raw_body))
            st, _, raw = _http_raw(port, method, path, headers=req_headers, body=raw_body)
            return st, json.loads(raw.decode("utf-8"))

        # Step 1: Import folder via API
        st, imp = _api("POST", "/api/import", {"folder": str(src), "source_domain": "browser_e2e"})
        assert st == 200 and imp["ingested_count"] == 6

        # Step 2: Run Dedup via API
        st, dedup_res = _api("POST", "/api/dedup", {})
        assert st == 200 and dedup_res["total_assets"] == 6

        # Step 3: Search Gallery via API
        st, gal = _api("GET", "/api/gallery?q=arabesk")
        assert st == 200 and gal["total_count"] == 6

        # Step 4: Set Rights (eval + third_party_ai + training) via API
        st, r_res = _api(
            "POST", "/api/rights",
            {
                "all": True,
                "catalogue_eligible": True,
                "eval_eligible": True,
                "third_party_ai_processing_eligible": True,
                "training_eligible": True,
                "minors_excluded": True,
                "pii_redacted": True,
                "derived_artifact_cleared": True,
                "retention_deletion_ref": "ret_browser_e2e",
                "license_or_grant_ref": "owner_browser_test",
            },
        )
        assert st == 200 and r_res["updated_count"] == 6

        # Step 5: Build 6-tile contact sheet + blind prompt via API
        st, sheet_res = _api("POST", "/api/sheets", {"grid_size": 6, "mode": "quick", "presentation_seed": "br_s1"})
        assert st == 200
        sheet_id = sheet_res["sheet_id"]
        st, prompt_res = _api("POST", "/api/prompts", {"sheet_id": sheet_id, "target_hint": "openai_chatgpt"})
        assert st == 200 and "T01" in prompt_res["prompt_text"]

        # Step 6: Ingest 1+1 AI reviews with 1 disagreement + 1 rule conflict
        slot_by_idx = [t["slot_id"] for t in sheet_res["tiles"]]
        for family, model_id in (("openai_chatgpt", "gpt-test"), ("google_gemini", "gemini-test")):
            tiles = []
            for idx, slot_id in enumerate(slot_by_idx):
                if idx == 0:
                    concepts = {"arabesque": "present_strict" if family == "openai_chatgpt" else "absent", "plie": "absent"}
                    anat = {"working_leg_knee_state": "visibly_straight"}
                elif idx == 1:
                    concepts = {"arabesque": "present_strict", "plie": "absent"}
                    anat = {"working_leg_knee_state": "visibly_bent"}  # rule conflict!
                elif idx < 4:
                    concepts = {"arabesque": "present_strict", "plie": "absent"}
                    anat = {"working_leg_knee_state": "visibly_straight"}
                else:
                    concepts = {"arabesque": "absent", "plie": "present_strict"}
                    anat = {"working_leg_knee_state": "visibly_bent"}
                tiles.append(
                    {
                        "slot_id": slot_id, "image_observed": True, "camera_angle": "profile_90",
                        "visibility_flags": ["clear_full_body"], "anatomical_observations": anat,
                        "concepts": concepts, "abstention_reason": "NONE", "brief_visual_evidence": "browser e2e",
                    }
                )
            st, rev_res = _api(
                "POST", "/api/reviews",
                {
                    "sheet_id": sheet_id,
                    "provider_family": family,
                    "observed_model_id": model_id,
                    "raw_text": json.dumps(
                        {
                            "schema_version": "ft1_silver_panel_response.v1",
                            "sheet_id": sheet_id,
                            "profile_sha256": prompt_res["profile_sha256"],
                            "prompt_sha256": prompt_res["prompt_sha256"],
                            "provider_family": family,
                            "observed_model_id": model_id,
                            "tiles": tiles,
                        }
                    ),
                },
            )
            assert st == 200 and rev_res["import_status"] == "COMMITTED"

        # Step 7: Run Consensus + Rules (+optional MediaPipe) via API
        st, cons_res = _api("POST", "/api/consensus", {"panel_profile": "adaptive_1x1_starter"})
        assert st == 200 and cons_res["human_gold_accepted"] is False
        st, rules_res = _api("POST", "/api/rules", {"run_mediapipe": True})
        assert st == 200 and rules_res["evaluated_assets"] == 6

        # Step 8: Fetch 5-Tier Queue & Save Blind Human Adjudication via API
        st, q_res = _api("GET", "/api/queue?audit_seed=br_audit")
        assert st == 200 and len(q_res["items"]) >= 2
        first_q = q_res["items"][0]
        st, adj_res = _api(
            "POST", "/api/adjudicate",
            {
                "asset_id": first_q["asset_id"],
                "concept_id": first_q["concept_id"],
                "relevance_state": "IRRELEVANT",
                "queue_origin": f"P{first_q['tier']}",
                "blind_mode": True,
                "notes": "browser e2e adjudicated",
            },
        )
        assert st == 200 and adj_res["adjudication_id"].startswith("adj_")

        # Step 9: Run 7-Axis Split via API
        st, split_res = _api("POST", "/api/split", {"split_mode": "three_split", "seed": "br_split"})
        assert st == 200 and split_res["leakage_verified"] is True

        # Step 10: Run MNRL Candidate Mining via API
        st, cur_res = _api("POST", "/api/curation", {"mnrl_batch_size": 2, "split_mode": "three_split", "seed": "br_split"})
        assert st == 200 and cur_res["triplet_count"] >= 1

        # Step 11: Fetch Live Stats via API
        st, stats_res = _api("GET", "/api/stats")
        assert st == 200 and stats_res["total_assets"] == 6 and stats_res["human_gold_accepted"] is False

        # Step 12: Export Silver Bundle + 6 Sidecars via API
        st, exp_res = _api(
            "POST", "/api/export-preview",
            {"bundle_id": "browser-e2e-silver-v1", "split_mode": "three_split"},
        )
        assert st == 200 and exp_res["validation_valid"] is True and exp_res["human_gold_accepted"] is False
        assert len(exp_res["sidecars"]) == 6

        # Headless Chrome DOM + PNG screenshot check
        if CHROME_BIN.exists():
            chrome_profile = tmp_path / "chrome_e2e"
            chrome_profile.mkdir()
            screenshot_path = tmp_path / "workbench_e2e_screen.png"
            cmd_dom = [
                str(CHROME_BIN),
                "--headless", "--no-sandbox", "--disable-gpu",
                f"--user-data-dir={chrome_profile}",
                "--virtual-time-budget=2500",
                "--dump-dom",
                f"http://127.0.0.1:{port}/",
            ]
            proc_dom = subprocess.run(cmd_dom, capture_output=True, text=True, timeout=30, check=False)
            assert proc_dom.returncode == 0, f"Chrome dump-dom failed: {proc_dom.stderr}"
            dom = proc_dom.stdout
            assert 'data-workbench-ready="true"' in dom
            assert 'data-js-errors="0"' in dom
            for screen_id in ("screen-gallery", "screen-sheets", "screen-reviews", "screen-queue", "screen-export"):
                assert f'id="{screen_id}"' in dom

            cmd_shot = [
                str(CHROME_BIN),
                "--headless", "--no-sandbox", "--disable-gpu",
                f"--user-data-dir={chrome_profile}",
                "--window-size=1440,900",
                "--virtual-time-budget=2500",
                f"--screenshot={screenshot_path}",
                f"http://127.0.0.1:{port}/",
            ]
            proc_shot = subprocess.run(cmd_shot, capture_output=True, text=True, timeout=30, check=False)
            assert proc_shot.returncode == 0, f"Chrome screenshot failed: {proc_shot.stderr}"
            assert screenshot_path.is_file() and screenshot_path.stat().st_size > 1000
            assert screenshot_path.read_bytes().startswith(b"\x89PNG")
    finally:
        server.shutdown()
        server.server_close()
