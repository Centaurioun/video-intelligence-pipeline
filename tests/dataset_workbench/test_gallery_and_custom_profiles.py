from __future__ import annotations

from contextlib import closing
import json
from pathlib import Path

from PIL import Image
import pytest

from dataset_workbench.export_eg2 import load_workspace_profile
from dataset_workbench.gallery import GalleryPage, rebuild_fts_index, search_gallery
from dataset_workbench.profiles import (
    DomainProfile,
    load_domain_profile,
    register_domain_profile,
    validate_profile_payload,
)
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.vault import ingest_folder, update_asset_rights


def _seed_image(folder: Path, filename: str, color: tuple[int, int, int]) -> None:
    Image.new("RGB", (320, 240), color).save(folder / filename, format="PNG")


def _insert_dummy_sheet(db, profile: DomainProfile, sheet_id: str) -> None:
    db.execute(
        """
        INSERT INTO contact_sheets (
            sheet_id, profile_id, profile_sha256, grid_size,
            presentation_seed, session_variant_id, image_relpath, sheet_sha256,
            prompt_sha256, created_at
        ) VALUES (?, ?, ?, 4, 'seed_1', NULL, ?, ?, ?, '2026-12-05T00:00:00+00:00')
        """,
        (
            sheet_id,
            profile.profile_id,
            profile.profile_sha256,
            f"cache/sheets/{sheet_id}.png",
            "0" * 64,
            "1" * 64,
        ),
    )


def _insert_ai_review(
    db,
    *,
    session_id: str,
    sheet_id: str,
    provider_family: str,
    asset_id: str,
    slot_id: str,
    concepts: dict[str, str],
) -> None:
    db.execute(
        """
        INSERT INTO ai_review_sessions (
            session_id, sheet_id, provider_family, observed_model_id,
            profile_sha256, prompt_sha256, sheet_sha256,
            raw_response_relpath, raw_response_sha256, execution_mode,
            import_status, is_ai_silver, created_at
        ) VALUES (?, ?, ?, 'test-model', ?, ?, ?, ?, ?, 'MANUAL_WEB_UI_EXPORT_IMPORT', 'VALID', 1, '2026-12-05T00:00:00+00:00')
        """,
        (
            session_id,
            sheet_id,
            provider_family,
            "a" * 64,
            "b" * 64,
            "c" * 64,
            f"reviews/raw/{session_id}.raw.txt",
            "d" * 64,
        ),
    )
    db.execute(
        """
        INSERT INTO ai_tile_observations (
            observation_id, session_id, sheet_id, slot_id, asset_id,
            image_observed, camera_angle, visibility_flags_json,
            anatomical_observations_json, concepts_json, abstention_reason,
            brief_visual_evidence, status, raw_tile_json, created_at
        ) VALUES (?, ?, ?, ?, ?, 1, 'profile_90', '["clear_full_body"]', '{}', ?, 'NONE', 'synthetic', 'COMMITTED', '{}', '2026-12-05T00:00:00+00:00')
        """,
        (
            f"obs_{session_id}_{slot_id}",
            session_id,
            sheet_id,
            slot_id,
            asset_id,
            json.dumps(concepts),
        ),
    )


def test_multilingual_fts5_search_and_arabesk_ambiguity_warning(tmp_path: Path) -> None:
    src = tmp_path / "imgs"
    src.mkdir()
    _seed_image(src, "img_alpha.png", (200, 30, 30))
    _seed_image(src, "img_beta.png", (30, 200, 30))
    _seed_image(src, "img_gamma.png", (30, 30, 200))
    _seed_image(src, "yarım_puant_sahne.png", (180, 180, 30))

    ws = tmp_path / "ws"
    profile = load_domain_profile("ballet_v2")

    with closing(open_workspace_db(ws)) as db:
        report = ingest_folder(db, ws, src)
        assert report.ingested_count == 4
        by_name = {
            row[1]: row[0]
            for row in db.execute("SELECT asset_id, original_filename FROM assets").fetchall()
        }

        _insert_dummy_sheet(db, profile, "sht_01")
        with db:
            # img_alpha -> arabesque (unanimous 1+1)
            _insert_ai_review(
                db,
                session_id="rev_o1",
                sheet_id="sht_01",
                provider_family="openai_chatgpt",
                asset_id=by_name["img_alpha.png"],
                slot_id="T01",
                concepts={"arabesque": "present_strict"},
            )
            _insert_ai_review(
                db,
                session_id="rev_g1",
                sheet_id="sht_01",
                provider_family="google_gemini",
                asset_id=by_name["img_alpha.png"],
                slot_id="T01",
                concepts={"arabesque": "present_strict"},
            )
            # img_beta -> attitude_derriere (human adjudicated)
            db.execute(
                """
                INSERT INTO human_adjudications (
                    adjudication_id, asset_id, concept_id, relevance_state,
                    queue_origin, reviewer_id, blind_mode, notes, created_at
                ) VALUES ('adj_1', ?, 'attitude_derriere', 'STRICT', 'MANUAL_REVIEW', 'owner_local', 1, 'clear bent rear knee', '2026-12-05T00:00:00+00:00')
                """,
                (by_name["img_beta.png"],),
            )
            # img_gamma -> plie (human adjudicated)
            db.execute(
                """
                INSERT INTO human_adjudications (
                    adjudication_id, asset_id, concept_id, relevance_state,
                    queue_origin, reviewer_id, blind_mode, notes, created_at
                ) VALUES ('adj_2', ?, 'plie', 'STRICT', 'MANUAL_REVIEW', 'owner_local', 1, 'demi plie', '2026-12-05T00:00:00+00:00')
                """,
                (by_name["img_gamma.png"],),
            )

        indexed_count = rebuild_fts_index(db, profile)
        assert indexed_count == 4

        # Turkish "arabesk" finds arabesque asset and emits AMBIGUOUS_TERM warning
        res_arabesk = search_gallery(db, profile, query="arabesk")
        assert isinstance(res_arabesk, GalleryPage)
        assert [item.asset_id for item in res_arabesk.items] == [by_name["img_alpha.png"]]
        assert any(
            "AMBIGUOUS_TERM" in w and "arabesk" in w
            for w in res_arabesk.ambiguous_term_warnings
        )

        # Canonical French "arabesque" finds the same asset without Turkish collision warning
        res_arabesque_fr = search_gallery(db, profile, query="arabesque")
        assert [item.asset_id for item in res_arabesque_fr.items] == [by_name["img_alpha.png"]]
        assert res_arabesque_fr.ambiguous_term_warnings == ()

        # Turkish "atitüd" and ASCII-folded "atitud" both find attitude_derriere
        for q in ("atitüd", "atitud"):
            res_att = search_gallery(db, profile, query=q)
            assert [item.asset_id for item in res_att.items] == [by_name["img_beta.png"]]

        # French "plié" and ASCII-folded "plie" both find plie
        for q in ("plié", "plie"):
            res_plie = search_gallery(db, profile, query=q)
            assert [item.asset_id for item in res_plie.items] == [by_name["img_gamma.png"]]

        # Turkish dotless ı folding: "yarim puant" finds "yarım_puant_sahne.png"
        res_pointe = search_gallery(db, profile, query="yarim puant")
        assert [item.asset_id for item in res_pointe.items] == [by_name["yarım_puant_sahne.png"]]


def test_fts5_operator_sanitization_prevents_syntax_errors_and_wildcard_leaks(tmp_path: Path) -> None:
    src = tmp_path / "imgs"
    src.mkdir()
    _seed_image(src, "arabesque_studio.png", (100, 120, 140))
    _seed_image(src, "plie_stage.png", (60, 80, 100))

    ws = tmp_path / "ws"
    profile = load_domain_profile("ballet_v2")
    with closing(open_workspace_db(ws)) as db:
        ingest_folder(db, ws, src)
        rebuild_fts_index(db, profile)

        hostile_queries = [
            "arabesque NEAR plie",
            "arabesque NEAR/2 plie",
            "arabesque OR plie",
            "arabesque AND NOT plie",
            '"arabesque',
            'arabesque"',
            "arabesque*",
            "NEAR(arabesque, plie)",
            "searchable_text:arabesque",
            "{searchable_text}:arabesque",
        ]
        for q in hostile_queries:
            page = search_gallery(db, profile, query=q)
            assert isinstance(page, GalleryPage)

        # Punctuation/wildcard-only queries must return empty, never all rows
        for empty_tok_query in ("*", '""', "   ---   ", "^^^"):
            page = search_gallery(db, profile, query=empty_tok_query)
            assert page.total_count == 0
            assert page.items == ()


def test_gallery_facet_filters_and_pagination(tmp_path: Path) -> None:
    src = tmp_path / "imgs"
    src.mkdir()
    _seed_image(src, "a_consensus.png", (10, 20, 30))
    _seed_image(src, "b_escalated.png", (40, 50, 60))
    _seed_image(src, "c_human.png", (70, 80, 90))
    _seed_image(src, "d_single_unknown.png", (100, 110, 120))
    _seed_image(src, "e_unjudged.png", (130, 140, 150))

    ws = tmp_path / "ws"
    profile = load_domain_profile("ballet_v2")
    with closing(open_workspace_db(ws)) as db:
        ingest_folder(db, ws, src)
        by_name = {
            row[1]: row[0]
            for row in db.execute("SELECT asset_id, original_filename FROM assets").fetchall()
        }

        # Rights updates
        update_asset_rights(
            db,
            by_name["a_consensus.png"],
            catalogue_eligible=True,
            eval_eligible=True,
            third_party_ai_processing_eligible=True,
            training_eligible=False,
            minors_excluded=True,
            license_or_grant_ref="grant_eval",
        )
        update_asset_rights(
            db,
            by_name["c_human.png"],
            catalogue_eligible=True,
            eval_eligible=True,
            third_party_ai_processing_eligible=True,
            training_eligible=True,
            minors_excluded=True,
            license_or_grant_ref="grant_train",
            derived_artifact_cleared=True,
            retention_deletion_ref="ret_01",
        )

        _insert_dummy_sheet(db, profile, "sht_facets")
        with db:
            # a_consensus: 2 families agree
            _insert_ai_review(
                db,
                session_id="rev_a1",
                sheet_id="sht_facets",
                provider_family="openai_chatgpt",
                asset_id=by_name["a_consensus.png"],
                slot_id="T01",
                concepts={"arabesque": "present_strict"},
            )
            _insert_ai_review(
                db,
                session_id="rev_a2",
                sheet_id="sht_facets",
                provider_family="google_gemini",
                asset_id=by_name["a_consensus.png"],
                slot_id="T01",
                concepts={"arabesque": "present_strict"},
            )
            # b_escalated: 2 families disagree
            _insert_ai_review(
                db,
                session_id="rev_b1",
                sheet_id="sht_facets",
                provider_family="openai_chatgpt",
                asset_id=by_name["b_escalated.png"],
                slot_id="T02",
                concepts={"arabesque": "present_strict"},
            )
            _insert_ai_review(
                db,
                session_id="rev_b2",
                sheet_id="sht_facets",
                provider_family="google_gemini",
                asset_id=by_name["b_escalated.png"],
                slot_id="T02",
                concepts={"arabesque": "absent"},
            )
            # c_human: human adjudicated
            db.execute(
                """
                INSERT INTO human_adjudications (
                    adjudication_id, asset_id, concept_id, relevance_state,
                    queue_origin, reviewer_id, blind_mode, created_at
                ) VALUES ('adj_c', ?, 'tendu', 'STRICT', 'RANDOM_AUDIT', 'owner_local', 1, '2026-12-05T00:00:00+00:00')
                """,
                (by_name["c_human.png"],),
            )
            # d_single_unknown: single family uncertain -> UNKNOWN
            _insert_ai_review(
                db,
                session_id="rev_d1",
                sheet_id="sht_facets",
                provider_family="openai_chatgpt",
                asset_id=by_name["d_single_unknown.png"],
                slot_id="T03",
                concepts={"retire": "uncertain"},
            )

            # dup_cluster_id and dataset_splits
            db.execute(
                "UPDATE assets SET dup_cluster_id = 'dup_cluster_01' WHERE asset_id IN (?, ?)",
                (by_name["a_consensus.png"], by_name["b_escalated.png"]),
            )
            db.execute(
                """
                INSERT INTO dataset_splits (
                    split_version, asset_id, split_name, component_id, dup_cluster_id, split_digest, created_at
                ) VALUES
                    ('sv_1', ?, 'train', 'comp_1', 'dup_cluster_01', ?, '2026-12-05T00:00:00+00:00'),
                    ('sv_1', ?, 'test', 'comp_2', NULL, ?, '2026-12-05T00:00:00+00:00')
                """,
                (by_name["a_consensus.png"], "e" * 64, by_name["c_human.png"], "e" * 64),
            )

        rebuild_fts_index(db, profile)

        assert [
            i.asset_id
            for i in search_gallery(db, profile, consensus_status="AI_CONSENSUS_PROVISIONAL").items
        ] == [by_name["a_consensus.png"]]
        assert [
            i.asset_id
            for i in search_gallery(db, profile, consensus_status="ESCALATED_PENDING_REVIEW").items
        ] == [by_name["b_escalated.png"]]
        assert [
            i.asset_id
            for i in search_gallery(db, profile, consensus_status="HUMAN_AUDITED_SILVER").items
        ] == [by_name["c_human.png"]]
        assert [
            i.asset_id
            for i in search_gallery(db, profile, consensus_status="UNKNOWN").items
        ] == [by_name["d_single_unknown.png"]]
        assert [
            i.asset_id
            for i in search_gallery(db, profile, consensus_status="UNJUDGED").items
        ] == [by_name["e_unjudged.png"]]

        # Rights filter
        eval_page = search_gallery(
            db, profile, rights_filter={"eval_eligible": True, "training_eligible": False}
        )
        assert [i.asset_id for i in eval_page.items] == [by_name["a_consensus.png"]]

        # dup_cluster_id filter
        dup_page = search_gallery(db, profile, dup_cluster_id="dup_cluster_01")
        assert {i.asset_id for i in dup_page.items} == {
            by_name["a_consensus.png"],
            by_name["b_escalated.png"],
        }

        # split filter
        train_page = search_gallery(db, profile, split="train")
        assert [i.asset_id for i in train_page.items] == [by_name["a_consensus.png"]]

        # Pagination: limit / offset with deterministic ordering and full total_count
        all_page = search_gallery(db, profile, limit=10, offset=0)
        assert all_page.total_count == 5
        p1 = search_gallery(db, profile, limit=2, offset=0)
        p2 = search_gallery(db, profile, limit=2, offset=2)
        p3 = search_gallery(db, profile, limit=2, offset=4)
        assert p1.total_count == p2.total_count == p3.total_count == 5
        combined_ids = [i.asset_id for i in (*p1.items, *p2.items, *p3.items)]
        assert combined_ids == [i.asset_id for i in all_page.items]


def test_custom_performing_arts_profile_validation_registration_and_search(tmp_path: Path) -> None:
    flamenco_payload = {
        "profile_id": "flamenco_test_v1",
        "profile_version": "1.0.0",
        "concepts": [
            {
                "concept_id": "braceo_pose",
                "canonical_fr": "braceo",
                "family": "static_pose",
                "en_description": "curved overhead arm carriage in flamenco stance",
                "tr_aliases": ["flamenko kol"],
                "required_visible_evidence": "Both curved arms visible above shoulder line",
                "hard_negatives": ["floreo_pose"],
                "experiment_scope": "FT1_STATIC_IMAGE",
                "still_frame_sufficient": True,
            },
            {
                "concept_id": "floreo_pose",
                "canonical_fr": "floreo",
                "family": "static_pose",
                "en_description": "articulated wrist and finger rotation posture",
                "tr_aliases": ["bilek dönüşü"],
                "required_visible_evidence": "Hand and wrist articulation clearly visible",
                "hard_negatives": ["braceo_pose"],
                "experiment_scope": "FT1_STATIC_IMAGE",
                "still_frame_sufficient": True,
            },
            {
                "concept_id": "zapateado",
                "canonical_fr": "zapateado",
                "family": "dynamic_motion",
                "en_description": "rapid rhythmic percussive footwork sequence",
                "tr_aliases": ["ayak vuruşu"],
                "required_visible_evidence": "Ordered video sequence of heel/toe strikes",
                "hard_negatives": ["braceo_pose"],
                "experiment_scope": "FT2_DYNAMIC_VIDEO",
                "still_frame_sufficient": False,
            },
        ],
        "anatomical_cue_schema": {
            "arm_carriage": ["curved_overhead", "lowered_neutral", "not_visible_occluded"],
            "wrist_articulation": ["flexed_floreo", "neutral", "not_visible_occluded"],
        },
        "rule_definitions": [
            {
                "rule_id": "braceo_requires_overhead_arms",
                "concept_id": "braceo_pose",
                "outcome": "RULE_CONFLICT",
                "when": {"field": "arm_carriage", "equals": "lowered_neutral"},
                "rationale": "Braceo requires raised curved arms.",
            }
        ],
    }

    validated = validate_profile_payload(flamenco_payload)
    assert isinstance(validated, DomainProfile)
    assert validated.profile_id == "flamenco_test_v1"
    assert validated.still_frame_concepts("FT1_STATIC_IMAGE") == ("braceo_pose", "floreo_pose")
    assert validated.still_frame_concepts("FT2_DYNAMIC_VIDEO") == ()

    # Preserve 100% compatibility with built-in ballet_v2
    ballet = load_domain_profile("ballet_v2")
    assert len(ballet.concepts) == 32

    src = tmp_path / "flamenco_imgs"
    src.mkdir()
    _seed_image(src, "clip_frame_01.png", (210, 60, 60))
    _seed_image(src, "clip_frame_02.png", (60, 60, 210))

    ws = tmp_path / "ws_custom"
    with closing(open_workspace_db(ws)) as db:
        registered = register_domain_profile(db, flamenco_payload)
        assert registered.profile_sha256 == validated.profile_sha256
        loaded_from_db = load_workspace_profile(db)
        assert loaded_from_db.profile_id == "flamenco_test_v1"
        assert loaded_from_db.profile_sha256 == registered.profile_sha256

        ingest_folder(db, ws, src)
        by_name = {
            row[1]: row[0]
            for row in db.execute("SELECT asset_id, original_filename FROM assets").fetchall()
        }
        with db:
            db.execute(
                """
                INSERT INTO human_adjudications (
                    adjudication_id, asset_id, concept_id, relevance_state,
                    queue_origin, reviewer_id, blind_mode, created_at
                ) VALUES ('adj_flam_1', ?, 'braceo_pose', 'STRICT', 'MANUAL_REVIEW', 'owner_local', 1, '2026-12-05T00:00:00+00:00')
                """,
                (by_name["clip_frame_01.png"],),
            )
        rebuild_fts_index(db, registered)

        page = search_gallery(db, registered, query="flamenko kol")
        assert [i.asset_id for i in page.items] == [by_name["clip_frame_01.png"]]
        assert page.ambiguous_term_warnings == ()

        # Turkish diacritic/dotless-i folding on custom profile alias "bilek dönüşü"
        with db:
            db.execute(
                """
                INSERT INTO human_adjudications (
                    adjudication_id, asset_id, concept_id, relevance_state,
                    queue_origin, reviewer_id, blind_mode, created_at
                ) VALUES ('adj_flam_2', ?, 'floreo_pose', 'STRICT', 'MANUAL_REVIEW', 'owner_local', 1, '2026-12-05T00:00:00+00:00')
                """,
                (by_name["clip_frame_02.png"],),
            )
        rebuild_fts_index(db, registered)
        page_tr = search_gallery(db, registered, query="bilek donusu")
        assert [i.asset_id for i in page_tr.items] == [by_name["clip_frame_02.png"]]

    # Invalid custom profile payloads must fail closed
    bad_empty = dict(flamenco_payload, concepts=[])
    with pytest.raises(ValueError, match="DOMAIN_PROFILE_EMPTY_CONCEPTS"):
        validate_profile_payload(bad_empty)

    bad_ft2 = json.loads(json.dumps(flamenco_payload))
    bad_ft2["concepts"][2]["still_frame_sufficient"] = True
    with pytest.raises(ValueError, match="FT2_CONCEPT_CANNOT_BE_STILL_SUFFICIENT"):
        validate_profile_payload(bad_ft2)

    bad_rule_ref = json.loads(json.dumps(flamenco_payload))
    bad_rule_ref["rule_definitions"][0]["concept_id"] = "nonexistent_pose"
    with pytest.raises(ValueError, match="UNKNOWN_RULE_CONCEPT_ID"):
        validate_profile_payload(bad_rule_ref)

    bad_cue = json.loads(json.dumps(flamenco_payload))
    bad_cue["anatomical_cue_schema"]["arm_carriage"] = []
    with pytest.raises(ValueError, match="INVALID_ANATOMICAL_CUE_SCHEMA"):
        validate_profile_payload(bad_cue)

    bad_pid = dict(flamenco_payload, profile_id="../escape")
    with pytest.raises(ValueError, match="INVALID_PROFILE_ID"):
        validate_profile_payload(bad_pid)


def test_gallery_aligns_splits_fail_rules_and_consensus_thresholds(tmp_path: Path) -> None:
    src = tmp_path / "imgs"
    src.mkdir()
    _seed_image(src, "a_stale_split.png", (10, 20, 30))
    _seed_image(src, "b_rule_fail.png", (40, 50, 60))
    _seed_image(src, "c_four_of_five.png", (70, 80, 90))
    _seed_image(src, "d_single_present.png", (100, 110, 120))
    _seed_image(src, "e_single_occluded.png", (130, 140, 150))

    ws = tmp_path / "ws"
    profile = load_domain_profile("ballet_v2")
    with closing(open_workspace_db(ws)) as db:
        ingest_folder(db, ws, src)
        by_name = {
            row[1]: row[0]
            for row in db.execute("SELECT asset_id, original_filename FROM assets").fetchall()
        }
        _insert_dummy_sheet(db, profile, "sht_align")
        with db:
            # 1. Older split_version (sv_1) has a_stale_split in 'train', newer sv_2 excludes it (assigns only c_four_of_five to 'val')
            db.execute(
                """
                INSERT INTO dataset_splits (
                    split_version, asset_id, split_name, component_id, dup_cluster_id, split_digest, created_at
                ) VALUES
                    ('sv_1', ?, 'train', 'comp_1', NULL, ?, '2026-12-05T00:00:00+00:00'),
                    ('sv_2', ?, 'val', 'comp_2', NULL, ?, '2026-12-05T01:00:00+00:00')
                """,
                (
                    by_name["a_stale_split.png"],
                    "a" * 64,
                    by_name["c_four_of_five.png"],
                    "b" * 64,
                ),
            )

            # 2. b_rule_fail: two families unanimously vote present_strict, but rule_evaluations has FAIL
            for fam, sess in (("openai_chatgpt", "rev_f1"), ("google_gemini", "rev_f2")):
                _insert_ai_review(
                    db,
                    session_id=sess,
                    sheet_id="sht_align",
                    provider_family=fam,
                    asset_id=by_name["b_rule_fail.png"],
                    slot_id="T01",
                    concepts={"arabesque": "present_strict"},
                )
            db.execute(
                """
                INSERT INTO rule_evaluations (
                    evaluation_id, asset_id, concept_id, rule_outcome,
                    triggered_checks_json, advisory_flags_json, created_at
                ) VALUES ('eval_fail_1', ?, 'arabesque', 'FAIL', '[]', '[]', '2026-12-05T00:00:00+00:00')
                """,
                (by_name["b_rule_fail.png"],),
            )

            # 3. c_four_of_five: 4/5 (0.80) present_strict + 1/5 absent in openai_chatgpt + 1 not_observed,
            #    and 5/5 present_strict in google_gemini -> AI_CONSENSUS_PROVISIONAL
            for i in range(4):
                _insert_ai_review(
                    db,
                    session_id=f"rev_45_o_{i}",
                    sheet_id="sht_align",
                    provider_family="openai_chatgpt",
                    asset_id=by_name["c_four_of_five.png"],
                    slot_id="T02",
                    concepts={"arabesque": "present_strict"},
                )
            _insert_ai_review(
                db,
                session_id="rev_45_o_4",
                sheet_id="sht_align",
                provider_family="openai_chatgpt",
                asset_id=by_name["c_four_of_five.png"],
                slot_id="T02",
                concepts={"arabesque": "absent"},
            )
            _insert_ai_review(
                db,
                session_id="rev_45_o_no",
                sheet_id="sht_align",
                provider_family="openai_chatgpt",
                asset_id=by_name["c_four_of_five.png"],
                slot_id="T02",
                concepts={"arabesque": "not_observed"},
            )
            for i in range(5):
                _insert_ai_review(
                    db,
                    session_id=f"rev_45_g_{i}",
                    sheet_id="sht_align",
                    provider_family="google_gemini",
                    asset_id=by_name["c_four_of_five.png"],
                    slot_id="T02",
                    concepts={"arabesque": "present_strict"},
                )

            # 4. d_single_present: single-family present_strict -> ESCALATED_PENDING_REVIEW
            _insert_ai_review(
                db,
                session_id="rev_sp",
                sheet_id="sht_align",
                provider_family="openai_chatgpt",
                asset_id=by_name["d_single_present.png"],
                slot_id="T03",
                concepts={"tendu": "present_strict"},
            )

            # 5. e_single_occluded: single-family not_visible_occluded -> UNKNOWN
            _insert_ai_review(
                db,
                session_id="rev_so",
                sheet_id="sht_align",
                provider_family="openai_chatgpt",
                asset_id=by_name["e_single_occluded.png"],
                slot_id="T04",
                concepts={"plie": "not_visible_occluded"},
            )

        rebuild_fts_index(db, profile)
        all_items = {item.asset_id: item for item in search_gallery(db, profile, limit=20).items}

        # Stale sv_1 train split ignored
        assert all_items[by_name["a_stale_split.png"]].split_name is None
        assert search_gallery(db, profile, split="train").total_count == 0
        assert [i.asset_id for i in search_gallery(db, profile, split="val").items] == [
            by_name["c_four_of_five.png"]
        ]

        # Status alignments with consensus.py
        assert all_items[by_name["b_rule_fail.png"]].consensus_status == "ESCALATED_PENDING_REVIEW"
        assert all_items[by_name["c_four_of_five.png"]].consensus_status == "AI_CONSENSUS_PROVISIONAL"
        assert all_items[by_name["d_single_present.png"]].consensus_status == "ESCALATED_PENDING_REVIEW"
        assert all_items[by_name["e_single_occluded.png"]].consensus_status == "UNKNOWN"

