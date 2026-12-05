from __future__ import annotations

from contextlib import closing
import json
from pathlib import Path
import sqlite3

import numpy as np
from PIL import Image
import pytest

from dataset_workbench.blind_prompt import render_blind_prompt
from dataset_workbench.contact_sheet import build_contact_sheet
from dataset_workbench.curation import CuratedTripletPlan, generate_mnrl_candidates
from dataset_workbench.profiles import DomainProfile, load_domain_profile
from dataset_workbench.review_ingest import import_review_response
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.splitting import SplitAssignment, compute_source_aware_split
from dataset_workbench.vault import ingest_folder, update_asset_rights
from eg2_research.contracts import (
    SPLIT_NAMES,
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    RightsRecord,
    SampleRecord,
    SplitLeakageError,
    validate_dataset_bundle,
    validate_group_disjoint_splits,
)
from eg2_research.eval_harness import RankedRow, evaluate_arm_rankings
from eg2_research.ft0_package import build_sample_concept_maps, validate_mnrl_batches


def _make_distinct_image(seed: int, width: int = 128, height: int = 96) -> Image.Image:
    rng = np.random.default_rng(seed)
    base = rng.integers(0, 255, size=(height // 8, width // 8, 3), dtype=np.uint8)
    arr = np.repeat(np.repeat(base, 8, axis=0), 8, axis=1)
    return Image.fromarray(arr, mode="RGB")


def _create_assets_with_rights(
    tmp_path: Path,
    specs: list[dict[str, object]],
) -> tuple[Path, sqlite3.Connection, DomainProfile, dict[str, str]]:
    """Ingest synthetic images into distinct folders/groups and configure explicit lineage & rights."""
    src_root = tmp_path / "src"
    src_root.mkdir()
    for idx, spec in enumerate(specs):
        folder = src_root / str(spec.get("folder", f"grp_{idx:02d}"))
        folder.mkdir(parents=True, exist_ok=True)
        fname = str(spec.get("filename", f"img_{idx:02d}.png"))
        img = spec.get("image")
        if img is None:
            img = _make_distinct_image(1000 + idx)
        assert isinstance(img, Image.Image)
        img.save(folder / fname)

    ws = tmp_path / "ws"
    db = open_workspace_db(ws)
    profile = load_domain_profile("ballet_v2")
    ingest_folder(db, ws, src_root)

    rows = db.execute(
        "SELECT asset_id, original_filename FROM assets ORDER BY created_at ASC, rowid ASC"
    ).fetchall()
    asset_by_name = {str(fname): str(aid) for aid, fname in rows}

    for idx, spec in enumerate(specs):
        fname = str(spec.get("filename", f"img_{idx:02d}.png"))
        aid = asset_by_name[fname]
        with db:
            db.execute(
                """
                UPDATE assets
                SET source_id = ?,
                    group_id = ?,
                    performer_group_id = ?,
                    session_id = ?,
                    derived_from_asset_id = ?,
                    dup_cluster_id = COALESCE(?, dup_cluster_id)
                WHERE asset_id = ?
                """,
                (
                    str(spec.get("source_id", f"src_{idx:02d}")),
                    str(spec.get("group_id", f"grp_{idx:02d}")),
                    str(spec.get("performer_group_id", f"pgrp_{idx:02d}")),
                    str(spec.get("session_id", f"sess_{idx:02d}")),
                    spec.get("derived_from_asset_id"),
                    spec.get("dup_cluster_id"),
                    aid,
                ),
            )
        training_ok = bool(spec.get("training_eligible", True))
        eval_ok = bool(spec.get("eval_eligible", True))
        update_asset_rights(
            db,
            aid,
            catalogue_eligible=True,
            eval_eligible=eval_ok,
            third_party_ai_processing_eligible=True,
            training_eligible=training_ok,
            minors_excluded=True,
            license_or_grant_ref="owner_test_split_curation",
            derived_artifact_cleared=training_ok,
            retention_deletion_ref="ret_test_90d" if training_ok else None,
        )
    return ws, db, profile, asset_by_name


def _submit_1plus1_votes(
    db: sqlite3.Connection,
    ws: Path,
    profile: DomainProfile,
    *,
    asset_ids: list[str],
    chatgpt_votes: dict[str, dict[str, str]],
    gemini_votes: dict[str, dict[str, str]],
    seed: str = "curation_seed",
) -> None:
    grid_size = 4 if len(asset_ids) <= 4 else (6 if len(asset_ids) <= 6 else (9 if len(asset_ids) <= 9 else 12))
    for offset in range(0, len(asset_ids), grid_size):
        chunk = asset_ids[offset : offset + grid_size]
        sheet = build_contact_sheet(
            db,
            ws,
            profile,
            asset_ids=chunk,
            grid_size=grid_size,  # type: ignore[arg-type]
            presentation_seed=f"{seed}_{offset}",
            cell_size=128,
        )
        prompt = render_blind_prompt(db, ws, profile, sheet.sheet_id)
        slot_by_asset = {t.asset_id: t.slot_id for t in sheet.tiles}

        for family, model_id, votes_map in (
            ("openai_chatgpt", "gpt-test", chatgpt_votes),
            ("google_gemini", "gemini-test", gemini_votes),
        ):
            tiles = []
            for aid in chunk:
                slot_id = slot_by_asset[aid]
                tiles.append(
                    {
                        "slot_id": slot_id,
                        "image_observed": True,
                        "camera_angle": "profile_90",
                        "visibility_flags": ["clear_full_body"],
                        "anatomical_observations": {},
                        "concepts": votes_map.get(aid, {}),
                        "abstention_reason": "NONE",
                        "brief_visual_evidence": "synthetic split curation fixture",
                    }
                )
            payload = {
                "schema_version": "ft1_silver_panel_response.v1",
                "sheet_id": sheet.sheet_id,
                "profile_sha256": profile.profile_sha256,
                "prompt_sha256": prompt.prompt_sha256,
                "provider_family": family,
                "observed_model_id": model_id,
                "tiles": tiles,
            }
            import_review_response(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                provider_family=family,
                raw_text=json.dumps(payload),
                observed_model_id=model_id,
            )


def _sample_record_from_db(db: sqlite3.Connection, aid: str) -> SampleRecord:
    row = db.execute(
        """
        SELECT a.source_id, a.source_revision_sha256, a.group_id,
               a.performer_group_id, a.session_id, a.derived_from_asset_id,
               r.eval_eligible, r.training_eligible, r.third_party_ai_processing_eligible,
               r.minors_excluded, r.pii_redacted, r.derived_artifact_cleared,
               r.license_or_grant_ref, r.retention_deletion_ref
        FROM assets a
        JOIN asset_rights r ON a.asset_id = r.asset_id
        WHERE a.asset_id = ?
        """,
        (aid,),
    ).fetchone()
    assert row is not None
    return SampleRecord(
        sample_id=aid,
        source_id=str(row[0]),
        source_revision_sha256=str(row[1]),
        group_id=str(row[2]),
        performer_group_id=str(row[3]),
        session_id=str(row[4]),
        derived_from_asset_id=str(row[5]) if row[5] else None,
        modality="image",
        temporal=None,
        rights=RightsRecord(
            rights_cleared=bool(row[6] or row[7]),
            training_cleared=bool(row[7]),
            cloud_transfer_cleared=bool(row[8]),
            minors_excluded=bool(row[9]),
            license_or_grant_ref=str(row[12]),
            pii_redacted=bool(row[10]),
            derived_artifact_cleared=bool(row[11]),
            retention_deletion_ref=str(row[13]) if row[13] else None,
        ),
        synthetic_only=True,
    )


def test_transitive_7axis_closure_preserves_original_lineage_keys(tmp_path: Path) -> None:
    specs = [
        # a1 and a2 share group_id="studio_A" with DIFFERENT dup_cluster_ids
        {
            "filename": "a1.png",
            "source_id": "src_a1",
            "group_id": "studio_A",
            "performer_group_id": "perf_1",
            "session_id": "sess_1",
            "dup_cluster_id": "dup_cluster_1",
        },
        {
            "filename": "a2.png",
            "source_id": "src_a2",
            "group_id": "studio_A",
            "performer_group_id": "perf_2",
            "session_id": "sess_2",
            "dup_cluster_id": "dup_cluster_2",
        },
        # a3 has DIFFERENT group_id="studio_B" but shares dup_cluster_2 with a2 -> transitive closure {a1, a2, a3}
        {
            "filename": "a3.png",
            "source_id": "src_a3",
            "group_id": "studio_B",
            "performer_group_id": "perf_3",
            "session_id": "sess_3",
            "dup_cluster_id": "dup_cluster_2",
        },
        # b1 and c1 are independent components so 3-split is feasible
        {
            "filename": "b1.png",
            "source_id": "src_b1",
            "group_id": "studio_C",
            "performer_group_id": "perf_4",
            "session_id": "sess_4",
            "dup_cluster_id": "dup_cluster_3",
        },
        {
            "filename": "c1.png",
            "source_id": "src_c1",
            "group_id": "studio_D",
            "performer_group_id": "perf_5",
            "session_id": "sess_5",
            "dup_cluster_id": "dup_cluster_4",
        },
    ]
    _, db, _, by_name = _create_assets_with_rights(tmp_path, specs)
    with closing(db):
        assignment = compute_source_aware_split(db, split_mode="three_split", seed="seed_7axis")
        assert isinstance(assignment, SplitAssignment)

        a1, a2, a3 = by_name["a1.png"], by_name["a2.png"], by_name["a3.png"]
        b1, c1 = by_name["b1.png"], by_name["c1.png"]

        # Review Focus #2: a1, a2 (same group_id, different dup_cluster_id) and a3 (same dup_cluster_id)
        # MUST land in the exact same component and split.
        assert assignment.component_by_sample_id[a1] == assignment.component_by_sample_id[a2]
        assert assignment.component_by_sample_id[a2] == assignment.component_by_sample_id[a3]
        assert assignment.split_by_sample_id[a1] == assignment.split_by_sample_id[a2]
        assert assignment.split_by_sample_id[a2] == assignment.split_by_sample_id[a3]
        assert set(assignment.split_by_sample_id.values()) == {"train", "val", "test"}

        # Original lineage columns MUST remain verbatim in DB (never overwritten by dup_cluster_id/component)
        row_a1 = db.execute(
            "SELECT source_id, group_id, performer_group_id, session_id, dup_cluster_id FROM assets WHERE asset_id = ?",
            (a1,),
        ).fetchone()
        assert row_a1 == ("src_a1", "studio_A", "perf_1", "sess_1", "dup_cluster_1")

        # contracts.validate_group_disjoint_splits must detect leakage on dup_cluster_id via extra_group_axes
        samples = [_sample_record_from_db(db, sid) for sid in (a1, a2, a3, b1, c1)]
        bad_splits = dict(assignment.split_by_sample_id)
        bad_splits[a3] = "val" if bad_splits[a2] != "val" else "test"
        with pytest.raises(SplitLeakageError, match="LEAKAGE_DETECTED"):
            validate_group_disjoint_splits(
                samples,
                bad_splits,
                extra_group_axes={"dup_cluster_id": assignment.dup_cluster_by_sample_id},
            )


def test_eval_only_bundle_and_eval_harness_accept_required_splits_and_extra_group_axes(
    tmp_path: Path,
) -> None:
    specs = [
        {"filename": "t1.png", "dup_cluster_id": "dup_t1", "training_eligible": False},
        {"filename": "t2.png", "dup_cluster_id": "dup_t2", "training_eligible": False},
        {"filename": "t3.png", "dup_cluster_id": "dup_t3", "training_eligible": False},
    ]
    _, db, profile, by_name = _create_assets_with_rights(tmp_path, specs)
    with closing(db):
        assignment = compute_source_aware_split(db, split_mode="eval_only", seed="eval_seed")
        assert set(assignment.split_by_sample_id.values()) == {"test"}

        samples = tuple(_sample_record_from_db(db, sid) for sid in sorted(by_name.values()))
        concept = profile.concept_by_id("arabesque")
        query = QuerySpec("qry_arabesque", "arabesque", "FR", "arabesque", "image", True, True)
        judgments = tuple(
            JudgmentRecord(
                query_id=query.query_id,
                sample_id=s.sample_id,
                reviewer_id="ai_silver",
                relevance_state="STRICT" if idx == 0 else "IRRELEVANT",
                grade=3 if idx == 0 else 0,
                evidence_class="EDITORIAL_INFERENCE",
                evidence_status="SYNTHETIC_FIXTURE",
                synthetic_only=True,
            )
            for idx, s in enumerate(samples)
        )
        bundle = DatasetBundle(
            bundle_id="ft1-silver-eval-only-check",
            samples=samples,
            concepts=(concept,),
            queries=(query,),
            judgments=judgments,
            triplets=(),
            split_by_sample_id=assignment.split_by_sample_id,
            synthetic_only=True,
            human_gold_accepted=False,
        )

        # Default SPLIT_NAMES still fails on empty train/val (zero breaking change)
        default_report = validate_dataset_bundle(bundle)
        assert not default_report.valid
        assert any("EMPTY_REQUIRED_SPLITS" in err for err in default_report.errors)

        # Additive kwargs allow eval_only validation and forward extra_group_axes
        eval_report = validate_dataset_bundle(
            bundle,
            required_splits=frozenset({"test"}),
            extra_group_axes={"dup_cluster_id": assignment.dup_cluster_by_sample_id},
        )
        assert eval_report.valid, eval_report.errors
        assert eval_report.split_counts == {"test": 3, "train": 0, "val": 0}

        # eval_harness.evaluate_arm_rankings forwards both kwargs cleanly
        rankings = {
            query.query_id: [
                RankedRow(candidate_id=s.sample_id, rank=idx + 1, score=1.0 - 0.1 * idx, space_id="sp_b1")
                for idx, s in enumerate(samples)
            ]
        }
        arm_report = evaluate_arm_rankings(
            bundle,
            arm_id="B1",
            space_id="sp_b1",
            query_space_id="sp_b1",
            rankings_by_query=rankings,
            split="test",
            required_splits=frozenset({"test"}),
            extra_group_axes={"dup_cluster_id": assignment.dup_cluster_by_sample_id},
        )
        assert arm_report.split == "test"
        assert arm_report.overall.strict.p_at_1 == 1.0


def test_mnrl_curation_filters_broad_only_and_unknown_and_packs_valid_batches(
    tmp_path: Path,
) -> None:
    # 8 train-eligible samples + 6 eval-only samples across distinct components -> 8 train, 3 val, 3 test
    specs = [
        {"filename": "arab_strict.png", "training_eligible": True},
        {"filename": "att_strict.png", "training_eligible": True},
        {"filename": "plie_strict.png", "training_eligible": True},
        {"filename": "retire_strict.png", "training_eligible": True},
        {"filename": "arab_broad_only.png", "training_eligible": True},
        {"filename": "arab_unknown.png", "training_eligible": True},
        {"filename": "easy_non_ballet.png", "training_eligible": True},
        {"filename": "tutu_shortcut.png", "training_eligible": True},
        {"filename": "eval_only_1.png", "training_eligible": False},
        {"filename": "eval_only_2.png", "training_eligible": False},
        {"filename": "eval_only_3.png", "training_eligible": False},
        {"filename": "eval_only_4.png", "training_eligible": False},
        {"filename": "eval_only_5.png", "training_eligible": False},
        {"filename": "eval_only_6.png", "training_eligible": False},
    ]
    ws, db, profile, by_name = _create_assets_with_rights(tmp_path, specs)
    with closing(db):
        assignment = compute_source_aware_split(db, split_mode="three_split", seed="mnrl_seed")
        # Verify eval_only items stayed out of train and all 8 training_eligible items landed in train
        for eval_name in (
            "eval_only_1.png",
            "eval_only_2.png",
            "eval_only_3.png",
            "eval_only_4.png",
            "eval_only_5.png",
            "eval_only_6.png",
        ):
            assert assignment.split_by_sample_id[by_name[eval_name]] in ("val", "test")
        train_ids = sorted(
            sid for sid, sp in assignment.split_by_sample_id.items() if sp == "train"
        )
        assert len(train_ids) == 8

        a_arab = by_name["arab_strict.png"]
        a_att = by_name["att_strict.png"]
        a_plie = by_name["plie_strict.png"]
        a_ret = by_name["retire_strict.png"]
        a_broad = by_name["arab_broad_only.png"]
        a_unk = by_name["arab_unknown.png"]
        a_easy = by_name["easy_non_ballet.png"]
        a_tutu = by_name["tutu_shortcut.png"]

        votes_cg: dict[str, dict[str, str]] = {
            a_arab: {
                "arabesque": "present_strict",
                "attitude_derriere": "absent",
                "plie": "absent",
                "retire": "absent",
                "danse_non_ballet": "absent",
                "tutu": "absent",
            },
            a_att: {
                "arabesque": "absent",
                "attitude_derriere": "present_strict",
                "plie": "absent",
                "retire": "absent",
                "danse_non_ballet": "absent",
                "tutu": "absent",
            },
            a_plie: {
                "arabesque": "absent",
                "attitude_derriere": "absent",
                "plie": "present_strict",
                "retire": "absent",
                "danse_non_ballet": "absent",
                "tutu": "absent",
            },
            a_ret: {
                "arabesque": "absent",
                "attitude_derriere": "absent",
                "plie": "absent",
                "retire": "present_strict",
                "danse_non_ballet": "absent",
                "tutu": "absent",
            },
            a_broad: {
                "arabesque": "present_broad_only",
                "attitude_derriere": "absent",
                "plie": "absent",
                "retire": "absent",
                "danse_non_ballet": "absent",
                "tutu": "absent",
            },
            a_unk: {
                "arabesque": "uncertain",
                "attitude_derriere": "not_visible_occluded",
                "plie": "uncertain",
                "retire": "uncertain",
                "danse_non_ballet": "uncertain",
                "tutu": "uncertain",
            },
            a_easy: {
                "arabesque": "absent",
                "attitude_derriere": "absent",
                "plie": "absent",
                "retire": "absent",
                "danse_non_ballet": "present_strict",
                "tutu": "absent",
            },
            a_tutu: {
                "arabesque": "absent",
                "attitude_derriere": "absent",
                "plie": "absent",
                "retire": "absent",
                "danse_non_ballet": "absent",
                "tutu": "present_strict",
            },
        }
        # Gemini agrees on everything (1+1 starter agreement)
        votes_gm = {aid: dict(cdict) for aid, cdict in votes_cg.items()}
        _submit_1plus1_votes(
            db,
            ws,
            profile,
            asset_ids=train_ids,
            chatgpt_votes=votes_cg,
            gemini_votes=votes_gm,
        )

        plan = generate_mnrl_candidates(db, profile, assignment, mnrl_batch_size=4)
        assert isinstance(plan, CuratedTripletPlan)
        assert plan.positive_count >= 4
        assert plan.easy_negative_count >= 1
        assert plan.hard_negative_count >= 1
        assert len(plan.triplets) > 0

        # Review Focus #5: BROAD_ONLY never enters positive_sample_id or negative_sample_id for arabesque
        arab_triplets = [t for t in plan.triplets if t.concept_id == "arabesque"]
        assert arab_triplets
        assert all(t.positive_sample_id != a_broad for t in arab_triplets)
        assert all(t.negative_sample_id != a_broad for t in arab_triplets)
        # UNKNOWN never enters positives or negatives anywhere
        assert all(t.positive_sample_id != a_unk and t.negative_sample_id != a_unk for t in plan.triplets)
        # Only train samples appear in triplets
        assert all(
            assignment.split_by_sample_id[t.positive_sample_id] == "train"
            and assignment.split_by_sample_id[t.negative_sample_id] == "train"
            for t in plan.triplets
        )
        # Both easy_negative and hard_negative tiers are mined
        hn_types = {t.hard_negative_type for t in arab_triplets}
        assert "easy_negative" in hn_types
        assert "hard_negative_ontology_confusion" in hn_types
        assert "hard_negative_shortcut_trap" in hn_types

        # Verify dataset_splits persistence matches SplitAssignment
        db_split_rows = db.execute(
            "SELECT asset_id, split_name, component_id, dup_cluster_id, split_digest FROM dataset_splits WHERE split_version = ?",
            (assignment.split_version,),
        ).fetchall()
        assert len(db_split_rows) == len(specs)
        for db_aid, db_sp, db_cmp, _, db_dig in db_split_rows:
            assert assignment.split_by_sample_id[str(db_aid)] == str(db_sp)
            assert assignment.component_by_sample_id[str(db_aid)] == str(db_cmp)
            assert assignment.split_digest == str(db_dig)

        # Verify against ft0_package.build_sample_concept_maps + validate_mnrl_batches
        samples = tuple(_sample_record_from_db(db, sid) for sid in sorted(by_name.values()))
        queries = tuple(
            QuerySpec(f"qry_{cid}", cid, "FR", cid, "image", True, True)
            for cid in ("arabesque", "attitude_derriere", "plie", "retire", "danse_non_ballet", "tutu")
        )
        judgments = []
        rel_map = {
            "present_strict": ("STRICT", 3),
            "present_broad_only": ("BROAD_ONLY", 1),
            "absent": ("IRRELEVANT", 0),
            "uncertain": ("UNKNOWN", None),
            "not_visible_occluded": ("UNKNOWN", None),
        }
        for q in queries:
            assert q.concept_id is not None
            for aid in train_ids:
                vote = votes_cg[aid][q.concept_id]
                rel, grade = rel_map[vote]
                judgments.append(
                    JudgmentRecord(
                        query_id=q.query_id,
                        sample_id=aid,
                        reviewer_id="ai_silver",
                        relevance_state=rel,
                        grade=grade,
                        evidence_class="EDITORIAL_INFERENCE",
                        evidence_status="SYNTHETIC_FIXTURE",
                        synthetic_only=True,
                    )
                )
        bundle = DatasetBundle(
            bundle_id="ft1-silver-mnrl-verify",
            samples=samples,
            concepts=tuple(profile.concept_by_id(q.concept_id) for q in queries if q.concept_id),
            queries=queries,
            judgments=tuple(judgments),
            triplets=plan.triplets,
            split_by_sample_id=assignment.split_by_sample_id,
            synthetic_only=True,
            human_gold_accepted=False,
        )
        cmaps = build_sample_concept_maps(bundle)

        assert 1 in plan.packed_batches
        assert 4 in plan.packed_batches
        assert any(len(batch) >= 2 for batch in plan.packed_batches[4])

        bs1_flat = [t for batch in plan.packed_batches[1] for t in batch]
        validate_mnrl_batches(
            bs1_flat,
            1,
            sample_positive_concepts=cmaps.sample_positive_concepts,
            sample_unknown_concepts=cmaps.sample_unknown_concepts,
            sample_negative_concepts=cmaps.sample_negative_concepts,
            require_explicit_negative_verified=True,
        )
        bs4_flat = [t for batch in plan.packed_batches[4] for t in batch]
        validate_mnrl_batches(
            bs4_flat,
            4,
            sample_positive_concepts=cmaps.sample_positive_concepts,
            sample_unknown_concepts=cmaps.sample_unknown_concepts,
            sample_negative_concepts=cmaps.sample_negative_concepts,
            require_explicit_negative_verified=True,
        )


def test_cross_tier_gold_exclusion_rejects_sha_phash_source_and_performer_overlap(
    tmp_path: Path,
) -> None:
    arr_a = np.asarray(_make_distinct_image(701))
    arr_b = np.clip(arr_a.astype(np.int16) + 18, 0, 255).astype(np.uint8)
    specs = [
        {"filename": "silver_1.png", "image": Image.fromarray(arr_a, mode="RGB"), "source_id": "src_s1", "performer_group_id": "pgrp_s1"},
        {"filename": "silver_2.png", "image": Image.fromarray(arr_b, mode="RGB"), "source_id": "src_s2", "performer_group_id": "pgrp_s2"},
        {"filename": "silver_3.png", "source_id": "src_s3", "performer_group_id": "pgrp_s3"},
    ]
    _, db, _, by_name = _create_assets_with_rights(tmp_path, specs)
    with closing(db):
        s1_rec = _sample_record_from_db(db, by_name["silver_1.png"])
        s2_row = db.execute(
            "SELECT phash_hex FROM assets WHERE asset_id = ?",
            (by_name["silver_2.png"],),
        ).fetchone()
        assert s2_row is not None
        s2_phash = str(s2_row[0])

        def _make_gold_bundle(
            *,
            sample_id: str = "gold_smp_1",
            source_id: str = "gold_src_unique",
            source_sha: str = "f" * 64,
            performer_group_id: str = "gold_pgrp_unique",
        ) -> DatasetBundle:
            gs = SampleRecord(
                sample_id=sample_id,
                source_id=source_id,
                source_revision_sha256=source_sha,
                group_id="gold_grp_unique",
                performer_group_id=performer_group_id,
                session_id="gold_sess_unique",
                derived_from_asset_id=None,
                modality="image",
                temporal=None,
                rights=s1_rec.rights,
                synthetic_only=True,
            )
            return DatasetBundle(
                bundle_id="ft1-gold-ref",
                samples=(gs,),
                concepts=(load_domain_profile("ballet_v2").concept_by_id("arabesque"),),
                queries=(QuerySpec("q_gold", "arabesque", "FR", "arabesque", "image", True, True),),
                judgments=(
                    JudgmentRecord("q_gold", sample_id, "sme_gold", "STRICT", 3, None, "SYNTHETIC_FIXTURE", "v1", True),
                ),
                triplets=(),
                split_by_sample_id={sample_id: "test"},
                synthetic_only=True,
                human_gold_accepted=False,
            )

        # 1. Exact SHA-256 overlap
        with pytest.raises(SplitLeakageError, match="GOLD_EXCLUSION_OVERLAP"):
            compute_source_aware_split(
                db,
                split_mode="eval_only",
                seed="g1",
                gold_exclusion_bundle=_make_gold_bundle(source_sha=s1_rec.source_revision_sha256),
            )

        # 2. Perceptual pHash <= 8 overlap (1-bit flipped from s2_phash)
        flipped_int = int(s2_phash, 16) ^ 0x1
        near_phash = f"{flipped_int:016x}"
        with pytest.raises(SplitLeakageError, match="GOLD_EXCLUSION_OVERLAP"):
            compute_source_aware_split(
                db,
                split_mode="eval_only",
                seed="g2",
                gold_exclusion_bundle=_make_gold_bundle(),
                gold_phash_by_sample_id={"gold_smp_1": near_phash},
            )

        # 3. source_id overlap
        with pytest.raises(SplitLeakageError, match="GOLD_EXCLUSION_OVERLAP"):
            compute_source_aware_split(
                db,
                split_mode="eval_only",
                seed="g3",
                gold_exclusion_bundle=_make_gold_bundle(source_id="src_s3"),
            )

        # 4. performer_group_id overlap
        with pytest.raises(SplitLeakageError, match="GOLD_EXCLUSION_OVERLAP"):
            compute_source_aware_split(
                db,
                split_mode="eval_only",
                seed="g4",
                gold_exclusion_bundle=_make_gold_bundle(performer_group_id="pgrp_s3"),
            )

        # 5. Disjoint gold bundle + distant pHash (>8 bits) succeeds
        far_phash = f"{(int(s2_phash, 16) ^ 0xFFFFFFFFFFFFFFFF):016x}"
        ok = compute_source_aware_split(
            db,
            split_mode="eval_only",
            seed="g5",
            gold_exclusion_bundle=_make_gold_bundle(),
            gold_phash_by_sample_id={"gold_smp_1": far_phash},
        )
        assert len(ok.split_by_sample_id) == 3


def test_curation_respects_human_adjudications_rule_conflicts_and_small_concept_counts(
    tmp_path: Path,
) -> None:
    specs = [
        {"filename": "p1.png", "training_eligible": True},
        {"filename": "p2.png", "training_eligible": True},
        {"filename": "n1.png", "training_eligible": True},
        {"filename": "v1.png", "training_eligible": False},
        {"filename": "t1.png", "training_eligible": False},
    ]
    ws, db, profile, by_name = _create_assets_with_rights(tmp_path, specs)
    with closing(db):
        # Fewer than 3 components fails closed in three_split; here we have 5 components -> succeeds
        assignment = compute_source_aware_split(db, split_mode="three_split", seed="small_seed")
        train_ids = sorted(
            sid for sid, sp in assignment.split_by_sample_id.items() if sp == "train"
        )
        assert len(train_ids) == 3

        p1, p2, n1 = by_name["p1.png"], by_name["p2.png"], by_name["n1.png"]
        votes = {
            p1: {"arabesque": "present_strict", "plie": "absent"},
            p2: {"arabesque": "absent", "plie": "present_strict"},
            n1: {"arabesque": "absent", "plie": "absent"},
        }
        _submit_1plus1_votes(
            db,
            ws,
            profile,
            asset_ids=train_ids,
            chatgpt_votes=votes,
            gemini_votes=votes,
            seed="small_sheet",
        )
        # Inject RULE_CONFLICT on (p2, plie) -> consensus escalates to UNKNOWN unless human adjudicates
        with db:
            db.execute(
                """
                INSERT INTO rule_evaluations (
                    evaluation_id, asset_id, concept_id, rule_outcome,
                    triggered_checks_json, advisory_flags_json, created_at
                ) VALUES ('rev_rule_1', ?, 'plie', 'RULE_CONFLICT', '["knee_check"]', '[]', '2026-12-05T00:00:00Z')
                """,
                (p2,),
            )

        plan_conflict = generate_mnrl_candidates(
            db, profile, assignment, mnrl_batch_size=4, require_training_rights=True
        )
        # plie positive was escalated to UNKNOWN by RULE_CONFLICT -> excluded!
        assert all(t.concept_id != "plie" for t in plan_conflict.triplets)
        assert all(t.hard_negative_type == "hard_negative_verified_absent" for t in plan_conflict.triplets if t.negative_sample_id == n1)

        # Human adjudication resolves (p2, plie) back to STRICT -> both concepts pack into a 2-item batch even when mnrl_batch_size=4
        with db:
            db.execute(
                """
                INSERT INTO human_adjudications (
                    adjudication_id, asset_id, concept_id, relevance_state,
                    queue_origin, reviewer_id, blind_mode, created_at
                ) VALUES ('adj_1', ?, 'plie', 'STRICT', 'P2_RULE_CONFLICT', 'owner_local', 1, '2026-12-05T00:01:00Z')
                """,
                (p2,),
            )
        plan_resolved = generate_mnrl_candidates(
            db, profile, assignment, mnrl_batch_size=4, require_training_rights=True
        )
        assert {t.concept_id for t in plan_resolved.triplets} == {"arabesque", "plie"}
        assert len(plan_resolved.packed_batches[4]) == 1
        assert len(plan_resolved.packed_batches[4][0]) == 2


def test_three_split_fails_closed_without_training_rights_unless_explicit_fallback(
    tmp_path: Path,
) -> None:
    specs = [
        {"filename": "eval_1.png", "training_eligible": False, "eval_eligible": True},
        {"filename": "eval_2.png", "training_eligible": False, "eval_eligible": True},
        {"filename": "eval_3.png", "training_eligible": False, "eval_eligible": True},
        {"filename": "eval_4.png", "training_eligible": False, "eval_eligible": True},
    ]
    _, db, _, _ = _create_assets_with_rights(tmp_path, specs)
    with closing(db):
        with pytest.raises(SplitLeakageError, match="TRAINING_RIGHTS_REQUIRED_FOR_THREE_SPLIT"):
            compute_source_aware_split(db, split_mode="three_split", seed="no_train_seed")

        fallback = compute_source_aware_split(
            db,
            split_mode="three_split",
            seed="no_train_seed",
            allow_eval_only_train_fallback=True,
        )
        assert set(fallback.split_by_sample_id.values()) == {"train", "val", "test"}


def test_audit_stop_trigger_per_concept_and_overall_halts_triplet_promotion_and_export(
    tmp_path: Path,
) -> None:
    from dataset_workbench.export_eg2 import export_silver_bundle
    from dataset_workbench.queue import record_human_adjudication

    specs = [
        *({"filename": f"tr_{i:02d}.png", "training_eligible": True} for i in range(9)),
        *({"filename": f"ev_{i:02d}.png", "training_eligible": False} for i in range(7)),
    ]
    ws, db, profile, by_name = _create_assets_with_rights(tmp_path, specs)
    with closing(db):
        assignment = compute_source_aware_split(db, split_mode="three_split", seed="stop_trigger_split")
        train_ids = [by_name[f"tr_{i:02d}.png"] for i in range(9)]
        assert all(assignment.split_by_sample_id[aid] == "train" for aid in train_ids)

        votes: dict[str, dict[str, str]] = {}
        for idx, aid in enumerate(train_ids):
            if idx < 3:
                votes[aid] = {"plie": "present_strict", "arabesque": "absent", "retire": "absent"}
            elif idx < 6:
                votes[aid] = {"plie": "absent", "arabesque": "present_strict", "retire": "absent"}
            else:
                votes[aid] = {"plie": "absent", "arabesque": "absent", "retire": "present_strict"}

        _submit_1plus1_votes(
            db,
            ws,
            profile,
            asset_ids=train_ids,
            chatgpt_votes=votes,
            gemini_votes=votes,
            seed="stop_trigger_sheet",
        )

        # 9 clean plie + 9 clean retire + 2 clean arabesque + 1 wrong arabesque
        # -> overall error = 1/21 (~4.76% <= 10%), arabesque error = 1/3 (33.3% > 15%)
        for idx in range(9):
            aid = train_ids[idx]
            rel_plie = "STRICT" if idx < 3 else "IRRELEVANT"
            rel_retire = "STRICT" if idx >= 6 else "IRRELEVANT"
            record_human_adjudication(
                db, asset_id=aid, concept_id="plie", relevance_state=rel_plie, queue_origin="RANDOM_AUDIT"
            )
            record_human_adjudication(
                db, asset_id=aid, concept_id="retire", relevance_state=rel_retire, queue_origin="RANDOM_AUDIT"
            )
        for idx, rel_arab in ((3, "STRICT"), (4, "STRICT"), (5, "IRRELEVANT")):
            record_human_adjudication(
                db, asset_id=train_ids[idx], concept_id="arabesque", relevance_state=rel_arab, queue_origin="RANDOM_AUDIT"
            )

        plan_per_concept = generate_mnrl_candidates(
            db,
            profile,
            assignment,
            mnrl_batch_size=2,
            require_training_rights=True,
            audit_seed="audit_per_concept",
        )
        assert plan_per_concept.recalibration_halted is True
        assert "arabesque" in plan_per_concept.halted_concepts
        assert plan_per_concept.unanimous_audit_error_rate == pytest.approx(1.0 / 21.0, abs=1e-6)
        assert all(t.concept_id != "arabesque" for t in plan_per_concept.triplets)
        assert any(t.concept_id == "plie" for t in plan_per_concept.triplets)
        assert any(t.concept_id == "retire" for t in plan_per_concept.triplets)

        preview_partial = export_silver_bundle(
            db,
            ws,
            profile,
            bundle_id="halt-arabesque-v1",
            split_mode="three_split",
            synthetic_only=True,
            split_seed="stop_trigger_split",
            mnrl_batch_size=2,
            audit_seed="audit_per_concept",
            require_training_rights=True,
        )
        assert preview_partial.recalibration_halted is True
        assert "arabesque" in preview_partial.halted_concepts
        bundle_doc = json.loads((ws / preview_partial.bundle_path).read_text(encoding="utf-8"))
        manifest_doc = json.loads((ws / preview_partial.manifest_path).read_text(encoding="utf-8"))
        assert all(t["concept_id"] != "arabesque" for t in bundle_doc["triplets"])
        assert bundle_doc["recalibration_halted"] is True
        assert "arabesque" in bundle_doc["halted_concepts"]
        assert manifest_doc["stats_summary"]["recalibration_halted"] is True
        assert "arabesque" in manifest_doc["stats_summary"]["halted_concepts"]
        assert "mnrl_packed_triplet_counts" in bundle_doc
        assert "mnrl_leftover_triplet_count" in bundle_doc

        # Flip 2 plie adjudications -> 3/19 (~15.79% > 10% overall stop trigger) -> halt ALL promotion
        for idx in (0, 1):
            record_human_adjudication(
                db, asset_id=train_ids[idx], concept_id="plie", relevance_state="IRRELEVANT", queue_origin="RANDOM_AUDIT"
            )

        plan_all = generate_mnrl_candidates(
            db,
            profile,
            assignment,
            mnrl_batch_size=2,
            require_training_rights=True,
            audit_seed="audit_overall",
        )
        assert plan_all.recalibration_halted is True
        assert plan_all.triplets == ()
        assert plan_all.positive_count == 0
        assert {"arabesque", "plie", "retire"}.issubset(set(plan_all.halted_concepts))

        preview_all = export_silver_bundle(
            db,
            ws,
            profile,
            bundle_id="halt-all-v1",
            split_mode="three_split",
            synthetic_only=True,
            split_seed="stop_trigger_split",
            mnrl_batch_size=2,
            audit_seed="audit_overall",
            require_training_rights=True,
        )
        assert preview_all.recalibration_halted is True
        assert preview_all.triplet_count == 0
