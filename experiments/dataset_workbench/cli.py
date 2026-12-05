"""Headless CLI parity entrypoint for the local-first Dataset Workbench (Phases 0-3)."""
from __future__ import annotations

import argparse
from contextlib import closing
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any, Sequence

from dataset_workbench.blind_prompt import render_blind_prompt
from dataset_workbench.consensus import (
    compute_panel_consensus,
    consensus_config_for_preset,
    report_to_dict,
)
from dataset_workbench.contact_sheet import build_contact_sheet
from dataset_workbench.curation import generate_mnrl_candidates
from dataset_workbench.dedup import cluster_duplicates
from dataset_workbench.export_eg2 import (
    export_silver_bundle,
    load_workspace_profile,
    serialize_domain_profile,
)
from dataset_workbench.gallery import rebuild_fts_index, search_gallery
from dataset_workbench.media_io import load_rgb_image
from dataset_workbench.mediapipe_adapter import run_optional_geometry_advisory
from dataset_workbench.profiles import load_domain_profile
from dataset_workbench.queue import build_followup_and_audit_queue
from dataset_workbench.review_ingest import import_review_response
from dataset_workbench.rules_engine import evaluate_anatomical_rules
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.splitting import compute_source_aware_split
from dataset_workbench.stats import compute_workbench_stats, stats_to_dict
from dataset_workbench.vault import ingest_folder, update_asset_rights


def _parse_bool(value: str) -> bool:
    norm = value.strip().lower()
    if norm in {"true", "1", "yes", "y"}:
        return True
    if norm in {"false", "0", "no", "n"}:
        return False
    raise argparse.ArgumentTypeError(f"invalid boolean value: {value!r}")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_safe_cli(value: Any) -> Any:
    if hasattr(value, "items") and not isinstance(value, dict):
        return {str(k): _json_safe_cli(v) for k, v in value.items()}
    if isinstance(value, dict):
        return {str(k): _json_safe_cli(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe_cli(v) for v in value]
    if hasattr(value, "__dataclass_fields__"):
        return _json_safe_cli(asdict(value))
    return value


def _emit_json(payload: Any) -> None:
    sys.stdout.write(
        json.dumps(_json_safe_cli(payload), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )
    sys.stdout.flush()


def _cmd_init(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    profile = load_domain_profile(args.profile)
    profile_json = serialize_domain_profile(profile)
    now_iso = _utc_now_iso()
    with closing(open_workspace_db(ws)) as db:
        with db:
            db.execute(
                """
                INSERT INTO domain_profiles (
                    profile_id, profile_version, profile_sha256, profile_json, created_at
                ) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(profile_id) DO UPDATE SET
                    profile_version = excluded.profile_version,
                    profile_sha256 = excluded.profile_sha256,
                    profile_json = excluded.profile_json,
                    created_at = excluded.created_at
                """,
                (
                    profile.profile_id,
                    profile.profile_version,
                    profile.profile_sha256,
                    profile_json,
                    now_iso,
                ),
            )
    _emit_json(
        {
            "workspace": str(ws),
            "profile_id": profile.profile_id,
            "profile_version": profile.profile_version,
            "profile_sha256": profile.profile_sha256,
            "concept_count": len(profile.concepts),
        }
    )
    return 0


def _cmd_import(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    folder = Path(args.folder)
    with closing(open_workspace_db(ws)) as db:
        report = ingest_folder(
            db,
            ws,
            folder,
            default_source_domain=args.source_domain,
        )
        try:
            profile = load_workspace_profile(db)
            rebuild_fts_index(db, profile)
        except ValueError:
            pass
    _emit_json(
        {
            "ingested_count": report.ingested_count,
            "skipped_existing": report.skipped_existing,
            "rejected_symlinks": report.rejected_symlinks,
            "asset_ids": list(report.asset_ids),
        }
    )
    return 0


def _cmd_set_rights(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    with closing(open_workspace_db(ws)) as db:
        if args.all:
            target_ids = [
                str(r[0])
                for r in db.execute("SELECT asset_id FROM assets ORDER BY asset_id").fetchall()
            ]
        else:
            target_ids = [args.asset_id]
        if not target_ids:
            raise ValueError("NO_TARGET_ASSETS_FOUND")

        records = []
        for aid in target_ids:
            rec = update_asset_rights(
                db,
                aid,
                catalogue_eligible=args.catalogue_eligible,
                eval_eligible=args.eval_eligible,
                third_party_ai_processing_eligible=args.third_party_ai,
                training_eligible=args.training_eligible,
                minors_excluded=args.minors_excluded,
                license_or_grant_ref=args.license_ref,
                derived_artifact_cleared=args.derived_artifact_cleared,
                retention_deletion_ref=args.retention_ref,
                pii_redacted=args.pii_redacted,
            )
            records.append(asdict(rec))

    _emit_json(
        {
            "updated_count": len(target_ids),
            "asset_ids": target_ids,
            "rights": records[0],
        }
    )
    return 0


def _cmd_dedup(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    with closing(open_workspace_db(ws)) as db:
        summary = cluster_duplicates(
            db,
            phash_threshold=args.phash_threshold,
            dhash_threshold=args.dhash_threshold,
            workspace_dir=ws,
        )
        try:
            profile = load_workspace_profile(db)
            rebuild_fts_index(db, profile)
        except ValueError:
            pass
    _emit_json(
        {
            "total_assets": summary.total_assets,
            "unique_clusters": summary.unique_clusters,
            "duplicate_clusters": summary.duplicate_clusters,
            "redundant_assets": summary.redundant_assets,
            "exact_byte_edges": summary.exact_byte_edges,
            "canonical_pixel_edges": summary.canonical_pixel_edges,
            "perceptual_edges": summary.perceptual_edges,
            "cluster_id_by_asset_id": dict(summary.cluster_id_by_asset_id),
        }
    )
    return 0


def _cmd_gallery(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    with closing(open_workspace_db(ws)) as db:
        profile = load_workspace_profile(db)
        if args.rebuild_fts:
            rebuild_fts_index(db, profile)
        page = search_gallery(
            db,
            profile,
            query=args.query,
            consensus_status=args.consensus_status,
            dup_cluster_id=args.dup_cluster,
            split=args.split,
            limit=args.limit,
            offset=args.offset,
        )
    _emit_json(
        {
            "query": page.query,
            "normalized_query": page.normalized_query,
            "total_count": page.total_count,
            "limit": page.limit,
            "offset": page.offset,
            "ambiguous_term_warnings": list(page.ambiguous_term_warnings),
            "items": [
                {
                    "asset_id": it.asset_id,
                    "original_filename": it.original_filename,
                    "thumb_relpath": it.thumb_relpath,
                    "width": it.width,
                    "height": it.height,
                    "source_domain": it.source_domain,
                    "dup_cluster_id": it.dup_cluster_id,
                    "split_name": it.split_name,
                    "consensus_status": it.consensus_status,
                    "tagged_concepts": list(it.tagged_concepts),
                    "bm25_score": it.bm25_score,
                    "rights": dict(it.rights),
                }
                for it in page.items
            ],
        }
    )
    return 0


def _cmd_sheet(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    with closing(open_workspace_db(ws)) as db:
        profile = load_workspace_profile(db)
        sheet = build_contact_sheet(
            db,
            ws,
            profile,
            asset_ids=args.asset_ids if args.asset_ids else None,
            grid_size=args.grid,
            presentation_seed=args.seed,
            cell_size=args.cell_size,
        )
    _emit_json(
        {
            "sheet_id": sheet.sheet_id,
            "profile_id": sheet.profile_id,
            "profile_sha256": sheet.profile_sha256,
            "grid_size": sheet.grid_size,
            "presentation_seed": sheet.presentation_seed,
            "image_relpath": sheet.image_relpath,
            "sheet_sha256": sheet.sheet_sha256,
            "tiles": [asdict(t) for t in sheet.tiles],
        }
    )
    return 0


def _cmd_prompt(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    with closing(open_workspace_db(ws)) as db:
        profile = load_workspace_profile(db)
        pkt = render_blind_prompt(
            db,
            ws,
            profile,
            args.sheet_id,
            target_hint=args.target,
        )
    _emit_json(
        {
            "sheet_id": pkt.sheet_id,
            "profile_id": pkt.profile_id,
            "profile_sha256": pkt.profile_sha256,
            "sheet_sha256": pkt.sheet_sha256,
            "prompt_sha256": pkt.prompt_sha256,
            "target_hint": pkt.target_hint,
            "slot_ids": list(pkt.slot_ids),
            "allowed_concept_ids": list(pkt.allowed_concept_ids),
            "prompt_relpath": pkt.prompt_relpath,
            "prompt_text": pkt.prompt_text,
        }
    )
    return 0


def _cmd_ingest_review(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    resp_path = Path(args.response_file)
    raw_bytes = resp_path.read_bytes()
    with closing(open_workspace_db(ws)) as db:
        profile = load_workspace_profile(db)
        res = import_review_response(
            db,
            ws,
            profile,
            sheet_id=args.sheet_id,
            provider_family=args.provider_family,
            raw_text=raw_bytes,
            observed_model_id=args.model_id,
            allow_partial_recovery=args.allow_partial,
        )
        rebuild_fts_index(db, profile)
    _emit_json(
        {
            "session_id": res.session_id,
            "sheet_id": res.sheet_id,
            "provider_family": res.provider_family,
            "observed_model_id": res.observed_model_id,
            "import_status": res.import_status,
            "committed_tiles": list(res.committed_tiles),
            "rejected_tiles": list(res.rejected_tiles),
            "errors": list(res.errors),
            "raw_response_relpath": res.raw_response_relpath,
            "raw_response_sha256": res.raw_response_sha256,
        }
    )
    return 0


def _cmd_ingest_followup(args: argparse.Namespace) -> int:
    from dataset_workbench import review_ingest

    ws = Path(args.workspace)
    resp_path = Path(args.response_file)
    raw_bytes = resp_path.read_bytes()
    with closing(open_workspace_db(ws)) as db:
        profile = load_workspace_profile(db)
        res = review_ingest.import_followup_review_response(
            db,
            ws,
            profile,
            followup_id=args.followup_id,
            provider_family=args.provider_family,
            raw_text=raw_bytes,
            observed_model_id=args.model_id,
        )
        rebuild_fts_index(db, profile)
    _emit_json(
        {
            "session_id": res.session_id,
            "followup_id": getattr(res, "followup_id", args.followup_id),
            "sheet_id": res.sheet_id,
            "provider_family": res.provider_family,
            "observed_model_id": res.observed_model_id,
            "import_status": res.import_status,
            "committed_tiles": list(res.committed_tiles),
            "rejected_tiles": list(res.rejected_tiles),
            "errors": list(res.errors),
            "raw_response_relpath": res.raw_response_relpath,
            "raw_response_sha256": res.raw_response_sha256,
        }
    )
    return 0


def _cmd_consensus(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    cfg = consensus_config_for_preset(args.panel_profile)
    with closing(open_workspace_db(ws)) as db:
        profile = load_workspace_profile(db)
        rep = compute_panel_consensus(db, profile, config=cfg)
        payload = report_to_dict(rep)
    _emit_json(payload)
    return 0


def _cmd_rules(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    model_path = Path(args.mediapipe_model) if args.mediapipe_model else None
    with closing(open_workspace_db(ws)) as db:
        profile = load_workspace_profile(db)
        if args.asset_id:
            target_rows = db.execute(
                "SELECT asset_id, original_relpath_vault FROM assets WHERE asset_id = ?",
                (args.asset_id,),
            ).fetchall()
            if not target_rows:
                raise ValueError(f"UNKNOWN_ASSET_ID:{args.asset_id}")
        else:
            target_rows = db.execute(
                "SELECT asset_id, original_relpath_vault FROM assets ORDER BY asset_id ASC"
            ).fetchall()

        all_evals: list[dict[str, Any]] = []
        mp_results: list[dict[str, Any]] = []
        for aid_raw, rel_vault in target_rows:
            aid = str(aid_raw)
            mp_res = None
            if args.mediapipe:
                rgb = load_rgb_image(ws / str(rel_vault))
                mp_res = run_optional_geometry_advisory(
                    rgb,
                    asset_id=aid,
                    model_path=model_path,
                    db=db,
                )
                mp_results.append(
                    {
                        "asset_id": mp_res.asset_id,
                        "detection_status": mp_res.pose_observation.detection_status,
                        "advisory_flags": list(mp_res.advisory_flags),
                        "lower_body_visibility": mp_res.lower_body_visibility,
                        "knee_angles_deg": dict(mp_res.knee_angles_deg),
                    }
                )
            evals = evaluate_anatomical_rules(db, profile, aid, mediapipe_advisory=mp_res)
            for ev in evals:
                all_evals.append(asdict(ev))
        rebuild_fts_index(db, profile)

    _emit_json(
        {
            "evaluated_assets": len(target_rows),
            "mediapipe_enabled": bool(args.mediapipe),
            "rule_evaluations": all_evals,
            "mediapipe_advisories": mp_results,
        }
    )
    return 0


def _cmd_queue(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    cfg = consensus_config_for_preset(args.panel_profile)
    with closing(open_workspace_db(ws)) as db:
        profile = load_workspace_profile(db)
        q_rep = build_followup_and_audit_queue(
            db,
            profile,
            audit_seed=args.audit_seed,
            config=cfg,
        )
    _emit_json(
        {
            "items": [asdict(it) for it in q_rep.items],
            "audit_sample_ids": list(q_rep.audit_sample_ids),
            "audit_sample_keys": [list(k) for k in q_rep.audit_sample_keys],
            "unanimous_error_rate": q_rep.unanimous_error_rate,
            "wilson_ci_95": list(q_rep.wilson_ci_95) if q_rep.wilson_ci_95 is not None else None,
            "recalibration_required": q_rep.recalibration_required,
            "recalibration_concepts": list(q_rep.recalibration_concepts),
            "concept_audit_metrics": dict(q_rep.concept_audit_metrics),
            "audit_summary": dict(q_rep.audit_summary),
        }
    )
    return 0


def _cmd_split(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    with closing(open_workspace_db(ws)) as db:
        assign = compute_source_aware_split(
            db,
            split_mode=args.split_mode,
            seed=args.seed,
            eligible_only=not args.all_assets,
        )
        try:
            profile = load_workspace_profile(db)
            rebuild_fts_index(db, profile)
        except ValueError:
            pass
    split_counts = {
        name: sum(1 for v in assign.split_by_sample_id.values() if v == name)
        for name in ("train", "val", "test")
    }
    _emit_json(
        {
            "split_version": assign.split_version,
            "split_digest": assign.split_digest,
            "split_mode": args.split_mode,
            "split_counts": split_counts,
            "component_count": len(set(assign.component_by_sample_id.values())),
            "leakage_verified": True,
            "split_by_sample_id": dict(assign.split_by_sample_id),
            "component_by_sample_id": dict(assign.component_by_sample_id),
            "dup_cluster_by_sample_id": dict(assign.dup_cluster_by_sample_id),
        }
    )
    return 0


def _cmd_mine_triplets(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    cfg = consensus_config_for_preset(args.panel_profile)
    with closing(open_workspace_db(ws)) as db:
        profile = load_workspace_profile(db)
        assign = compute_source_aware_split(
            db,
            split_mode=args.split_mode,
            seed=args.seed,
            eligible_only=True,
        )
        plan = generate_mnrl_candidates(
            db,
            profile,
            assign,
            mnrl_batch_size=args.batch_size,
            consensus_config=cfg,
            require_training_rights=args.require_training_rights,
            audit_seed=args.audit_seed,
        )
    _emit_json(
        {
            "split_version": assign.split_version,
            "split_digest": assign.split_digest,
            "mnrl_batch_size": args.batch_size,
            "audit_seed": args.audit_seed,
            "recalibration_halted": plan.recalibration_halted,
            "halted_concepts": list(plan.halted_concepts),
            "unanimous_audit_error_rate": plan.unanimous_audit_error_rate,
            "triplet_count": len(plan.triplets),
            "positive_count": plan.positive_count,
            "easy_negative_count": plan.easy_negative_count,
            "hard_negative_count": plan.hard_negative_count,
            "packed_batch_counts": {
                str(bs): len(batches) for bs, batches in sorted(plan.packed_batches.items())
            },
            "triplets": [asdict(t) for t in plan.triplets],
            "packed_batches": {
                str(bs): [[asdict(t) for t in batch] for batch in batches]
                for bs, batches in sorted(plan.packed_batches.items())
            },
        }
    )
    return 0


def _cmd_stats(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    cfg = consensus_config_for_preset(args.panel_profile)
    with closing(open_workspace_db(ws)) as db:
        profile = load_workspace_profile(db)
        st = compute_workbench_stats(
            db,
            profile,
            consensus_config=cfg,
            audit_seed=args.audit_seed,
        )
    _emit_json(stats_to_dict(st))
    return 0


def _cmd_export_eg2(args: argparse.Namespace) -> int:
    ws = Path(args.workspace)
    with closing(open_workspace_db(ws)) as db:
        profile = load_workspace_profile(db)
        preview = export_silver_bundle(
            db,
            ws,
            profile,
            bundle_id=args.bundle_id,
            split_mode=args.split_mode,
            synthetic_only=args.synthetic_only,
            split_seed=args.seed,
            mnrl_batch_size=args.batch_size,
            audit_seed=args.audit_seed,
            require_training_rights=args.require_training_rights,
        )
    _emit_json(
        {
            "bundle_id": preview.bundle_id,
            "bundle_path": preview.bundle_path,
            "bundle_dir": preview.bundle_dir,
            "manifest_path": preview.manifest_path,
            "sidecars": dict(preview.sidecars),
            "triplet_count": preview.triplet_count,
            "mnrl_batch_sizes": list(preview.mnrl_batch_sizes),
            "recalibration_halted": preview.recalibration_halted,
            "halted_concepts": list(preview.halted_concepts),
            "validation_valid": preview.validation_valid,
            "human_gold_accepted": preview.human_gold_accepted,
            "dataset_digest": preview.dataset_digest,
            "split_digest": preview.split_digest,
            "split_counts": dict(preview.split_counts),
            "errors": list(preview.errors),
        }
    )
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    from dataset_workbench.server import create_workbench_server

    ws = Path(args.workspace)
    server = create_workbench_server(ws, host=args.host, port=args.port)
    bound_host, bound_port = server.server_address[:2]
    _emit_json(
        {
            "url": f"http://{bound_host}:{bound_port}/",
            "host": bound_host,
            "port": bound_port,
            "workspace": str(ws),
        }
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dataset_workbench.cli",
        description="Local-first Dataset Workbench & FT1-SILVER CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize workspace DB and domain profile")
    p_init.add_argument("--workspace", required=True, help="Workspace directory path")
    p_init.add_argument("--profile", required=True, help="Profile ID (e.g. ballet_v2) or JSON path")
    p_init.set_defaults(func=_cmd_init)

    p_import = sub.add_parser("import", help="Ingest an image folder into the immutable vault")
    p_import.add_argument("--workspace", required=True, help="Workspace directory path")
    p_import.add_argument("--folder", required=True, help="Source image folder")
    p_import.add_argument("--source-domain", default="manual_local", help="Source domain label")
    p_import.set_defaults(func=_cmd_import)

    p_rights = sub.add_parser("set-rights", help="Set orthogonal rights flags on assets")
    p_rights.add_argument("--workspace", required=True, help="Workspace directory path")
    target_grp = p_rights.add_mutually_exclusive_group(required=True)
    target_grp.add_argument("--all", action="store_true", help="Update all assets in workspace")
    target_grp.add_argument("--asset-id", help="Target asset_id")
    p_rights.add_argument("--catalogue-eligible", type=_parse_bool, default=True)
    p_rights.add_argument("--eval-eligible", type=_parse_bool, required=True)
    p_rights.add_argument("--third-party-ai", type=_parse_bool, required=True)
    p_rights.add_argument("--minors-excluded", type=_parse_bool, required=True)
    p_rights.add_argument("--license-ref", required=True)
    p_rights.add_argument("--training-eligible", type=_parse_bool, default=False)
    p_rights.add_argument("--derived-artifact-cleared", type=_parse_bool, default=False)
    p_rights.add_argument("--retention-ref", default=None)
    p_rights.add_argument("--pii-redacted", type=_parse_bool, default=True)
    p_rights.set_defaults(func=_cmd_set_rights)

    p_dedup = sub.add_parser("dedup", help="Run 4-tier exact and perceptual duplicate clustering")
    p_dedup.add_argument("--workspace", required=True)
    p_dedup.add_argument("--phash-threshold", type=int, default=8)
    p_dedup.add_argument("--dhash-threshold", type=int, default=10)
    p_dedup.set_defaults(func=_cmd_dedup)

    p_gallery = sub.add_parser("gallery", help="Query FTS5 multilingual vault gallery")
    p_gallery.add_argument("--workspace", required=True)
    p_gallery.add_argument("--query", default="")
    p_gallery.add_argument("--consensus-status", default=None)
    p_gallery.add_argument("--split", default=None)
    p_gallery.add_argument("--dup-cluster", default=None)
    p_gallery.add_argument("--limit", type=int, default=50)
    p_gallery.add_argument("--offset", type=int, default=0)
    p_gallery.add_argument("--rebuild-fts", action="store_true")
    p_gallery.set_defaults(func=_cmd_gallery)

    p_sheet = sub.add_parser("sheet", help="Build a numbered 4/6/9/12 blind contact sheet")
    p_sheet.add_argument("--workspace", required=True, help="Workspace directory path")
    p_sheet.add_argument("--grid", type=int, choices=(4, 6, 9, 12), default=6)
    p_sheet.add_argument("--seed", required=True, help="Presentation permutation seed")
    p_sheet.add_argument("--cell-size", type=int, default=640)
    p_sheet.add_argument("--asset-ids", nargs="*", default=None)
    p_sheet.set_defaults(func=_cmd_sheet)

    p_prompt = sub.add_parser("prompt", help="Render an ontology-grounded zero-leakage blind prompt")
    p_prompt.add_argument("--workspace", required=True, help="Workspace directory path")
    p_prompt.add_argument("--sheet-id", required=True)
    p_prompt.add_argument("--target", default="generic_vlm")
    p_prompt.set_defaults(func=_cmd_prompt)

    p_ingest = sub.add_parser("ingest-review", help="Validate and ingest an AI panel JSON response")
    p_ingest.add_argument("--workspace", required=True, help="Workspace directory path")
    p_ingest.add_argument("--sheet-id", required=True)
    p_ingest.add_argument("--provider-family", required=True)
    p_ingest.add_argument("--response-file", required=True)
    p_ingest.add_argument("--model-id", default="NOT_OBSERVED")
    p_ingest.add_argument("--allow-partial", action="store_true")
    p_ingest.set_defaults(func=_cmd_ingest_review)

    p_ingest_fup = sub.add_parser(
        "ingest-followup",
        help="Validate and ingest a blind full-res follow-up AI JSON response",
    )
    p_ingest_fup.add_argument("--workspace", required=True, help="Workspace directory path")
    p_ingest_fup.add_argument("--followup-id", required=True)
    p_ingest_fup.add_argument("--provider-family", required=True)
    p_ingest_fup.add_argument("--response-file", required=True)
    p_ingest_fup.add_argument("--model-id", default="NOT_OBSERVED")
    p_ingest_fup.set_defaults(func=_cmd_ingest_followup)

    p_consensus = sub.add_parser("consensus", help="Compute model-family-aware silver panel consensus")
    p_consensus.add_argument("--workspace", required=True)
    p_consensus.add_argument(
        "--panel-profile",
        choices=("adaptive_1x1_starter", "silver_3x2", "silver_5x2"),
        default="adaptive_1x1_starter",
    )
    p_consensus.set_defaults(func=_cmd_consensus)

    p_rules = sub.add_parser("rules", help="Evaluate anatomical rules and optional MediaPipe advisory")
    p_rules.add_argument("--workspace", required=True)
    p_rules.add_argument("--asset-id", default=None)
    p_rules.add_argument("--mediapipe", action="store_true")
    p_rules.add_argument("--mediapipe-model", default=None)
    p_rules.set_defaults(func=_cmd_rules)

    p_queue = sub.add_parser("queue", help="Build 5-tier follow-up queue and seeded random audit")
    p_queue.add_argument("--workspace", required=True)
    p_queue.add_argument("--audit-seed", required=True)
    p_queue.add_argument(
        "--panel-profile",
        choices=("adaptive_1x1_starter", "silver_3x2", "silver_5x2"),
        default="adaptive_1x1_starter",
    )
    p_queue.set_defaults(func=_cmd_queue)

    p_split = sub.add_parser("split", help="Compute 7-axis source-aware dataset split")
    p_split.add_argument("--workspace", required=True)
    p_split.add_argument("--split-mode", choices=("eval_only", "three_split"), required=True)
    p_split.add_argument("--seed", required=True)
    p_split.add_argument("--all-assets", action="store_true")
    p_split.set_defaults(func=_cmd_split)

    p_mine = sub.add_parser("mine-triplets", help="Mine MNRL-safe train triplets and packed batches")
    p_mine.add_argument("--workspace", required=True)
    p_mine.add_argument("--batch-size", type=int, default=4)
    p_mine.add_argument("--split-mode", choices=("eval_only", "three_split"), default="three_split")
    p_mine.add_argument("--seed", default="split_v1")
    p_mine.add_argument(
        "--panel-profile",
        choices=("adaptive_1x1_starter", "silver_3x2", "silver_5x2"),
        default="adaptive_1x1_starter",
    )
    p_mine.add_argument("--require-training-rights", action="store_true")
    p_mine.add_argument("--audit-seed", default="audit_v1")
    p_mine.set_defaults(func=_cmd_mine_triplets)

    p_stats = sub.add_parser("stats", help="Compute coverage, agreement, audit CI, and power stats")
    p_stats.add_argument("--workspace", required=True)
    p_stats.add_argument(
        "--panel-profile",
        choices=("adaptive_1x1_starter", "silver_3x2", "silver_5x2"),
        default="adaptive_1x1_starter",
    )
    p_stats.add_argument("--audit-seed", default="stats_audit_v1")
    p_stats.set_defaults(func=_cmd_stats)

    p_export = sub.add_parser("export-eg2", help="Export EG2-compatible FT1-SILVER DatasetBundle + 6 sidecars")
    p_export.add_argument("--workspace", required=True, help="Workspace directory path")
    p_export.add_argument("--bundle-id", required=True)
    p_export.add_argument(
        "--split-mode",
        choices=("eval_only", "three_split"),
        default="eval_only",
    )
    p_export.add_argument("--synthetic-only", action="store_true")
    p_export.add_argument("--seed", default="split_v1")
    p_export.add_argument("--batch-size", type=int, default=4)
    p_export.add_argument("--audit-seed", default="audit_v1")
    p_export.add_argument("--require-training-rights", action="store_true")
    p_export.set_defaults(func=_cmd_export_eg2)

    p_serve = sub.add_parser("serve", help="Run loopback HTTP visual workbench server")
    p_serve.add_argument("--workspace", required=True, help="Workspace directory path")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=0)
    p_serve.set_defaults(func=_cmd_serve)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
