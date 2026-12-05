"""Black-box acceptance tests for Lane A & Continuity Deliverables 1-4 (08-11)."""
from __future__ import annotations

import json
from pathlib import Path
import re
import unittest

from eg2_research.contracts import (
    EVIDENCE_CLASSES,
    RELEVANCE_STATES,
    ConceptSpec,
    JudgmentRecord,
    RightsRecord,
    SampleRecord,
    validate_dataset_bundle,
    validate_group_disjoint_splits,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
RESEARCH_DIR = REPO_ROOT / "docs" / "research" / "eg2-multimodal-research-2026-12-04"
FORBIDDEN_USER_HOME_PREFIX = "/" + "Users/"

DELIVERABLE_FILES = (
    "08_FT0_TERMINAL_HANDOFF.md",
    "09_DATASET_DISCOVERY_AND_SUITABILITY_REGISTER.md",
    "dataset_suitability_register.json",
    "10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md",
    "ballet_concept_ontology_v2.json",
    "11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md",
)


class TestLaneADeliverablesHygiene(unittest.TestCase):
    """Verify Deliverable 1-4 files exist, are non-empty, and contain zero user-home literals."""

    def test_deliverables_exist_and_have_no_hardcoded_user_home_paths(self) -> None:
        for filename in DELIVERABLE_FILES:
            path = RESEARCH_DIR / filename
            with self.subTest(file=filename):
                self.assertTrue(path.is_file(), f"Missing deliverable: {path}")
                content = path.read_text(encoding="utf-8")
                self.assertGreater(len(content.strip()), 0, f"Empty deliverable: {path}")
                self.assertNotIn(
                    FORBIDDEN_USER_HOME_PREFIX,
                    content,
                    f"Hardcoded user-home literal found in {filename}",
                )

        self_content = Path(__file__).read_text(encoding="utf-8")
        self.assertNotIn(
            FORBIDDEN_USER_HOME_PREFIX,
            self_content,
            "Hardcoded user-home literal found in test_lane_a_deliverables.py",
        )


class TestDeliverable1FT0TerminalHandoff(unittest.TestCase):
    """Deliverable 1 (08_FT0_TERMINAL_HANDOFF.md) acceptance checks."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = (RESEARCH_DIR / "08_FT0_TERMINAL_HANDOFF.md").read_text(encoding="utf-8")

    def test_terminal_status_and_closed_disposition(self) -> None:
        self.assertIn(
            "FT0_PASS — COMPOSITE_EVIDENCE_WITH_POST_HOC_CHECKPOINT_VERIFICATION",
            self.text,
        )
        self.assertIn("CLOSED", self.text)
        self.assertIn("DO NOT REOPEN OR RERUN", self.text)

    def test_commit_lineage_r31_and_baseline_model_sha256_preserved(self) -> None:
        required_markers = (
            "embeddinggemma2_multimodal_research",
            "92788977033515770c58444592dbcc65fde31ae6",
            "b680b0e3723d65ffb3eaafa6cc201c44686b487e",
            "15ea14e60fa99d289a69ec5591667e7fb4fd69ce",
            "a068955deda07ca9a90ddf6d0153a9b23342edae",
            "ca5f16d5f7908b162079cadce32299a8051d039c",
            "b395cc30850cba502427d9ab6904456218137579123b3192bc38e02e43411828",
            "6f6c3a57a0bc036ead8af475cd56802b87c0532b1ea34264a93e079aec546a5f",
            "197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
            "baseline_weights_sha256_unchanged",
        )
        for marker in required_markers:
            with self.subTest(marker=marker):
                self.assertIn(marker, self.text)

    def test_both_historical_failures_and_composite_evidence_preserved(self) -> None:
        required_markers = (
            "ft0_local_exec",
            "12.552",
            "CalledProcessError",
            "ft0_local_exec_requalification_01",
            "14.912",
            "fresh_process_reload",
            "FT0_FAIL",
            "0.45093727111816406",
            "3,932,160",
            "868",
            "740,439,328",
            "f6a16f0b6dc83ee05078d51e25f6af3ab8ba4c30da02b79a3270889af9dac59a",
            "8205b0c125569363edcd1970a75fcbd91b305e8fe3fb7d055e117ac37ab6efe2",
            "ft0_post_hoc_checkpoint_verification.json",
            "POST_HOC_VERIFICATION_PASS",
            "0.012992797419428825",
            "modalities_preserved = true",
        )
        for marker in required_markers:
            with self.subTest(marker=marker):
                self.assertIn(marker, self.text)

    def test_explicit_scope_limitations_present(self) -> None:
        required_limitations = (
            "NOT_PERSISTED_IN_TRAINING_JSON_ATOL_PASSED_IN_RUN",
            "1-step",
            "LOCAL_MPS",
            "does **not** establish",
            "ballet/dance retrieval efficacy",
            "FT1",
            "FT2",
            "Gate promotion",
        )
        for marker in required_limitations:
            with self.subTest(marker=marker):
                self.assertIn(marker, self.text)


class TestDeliverable2DatasetRegister(unittest.TestCase):
    """Deliverable 2 (09_* & dataset_suitability_register.json) acceptance checks."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.register = json.loads(
            (RESEARCH_DIR / "dataset_suitability_register.json").read_text(encoding="utf-8")
        )
        cls.markdown = (
            RESEARCH_DIR / "09_DATASET_DISCOVERY_AND_SUITABILITY_REGISTER.md"
        ).read_text(encoding="utf-8")

    def test_json_top_level_and_required_categories_covered(self) -> None:
        self.assertEqual(self.register.get("schema_version"), 1)
        self.assertIsInstance(self.register.get("attribute_contract"), dict)
        datasets = self.register.get("datasets")
        self.assertIsInstance(datasets, list)
        self.assertGreaterEqual(len(datasets), 20)

        ids = [entry["id"] for entry in datasets]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate dataset IDs found")

        categories = {entry["category"] for entry in datasets}
        expected_categories = {
            "academic_ballet_dance",
            "movement_choreography_cultural",
            "open_licensed_media",
            "pose_estimation_mocap_benchmark",
            "commissioned_adult_demonstrator",
        }
        self.assertEqual(categories, expected_categories)

        required_candidates = {
            "ujannchor",
            "imperial_dance",
            "finedance",
            "choreomaster",
            "lets_dance",
            "dancedb_ucy",
            "aist_plusplus",
            "phantomdance",
            "kinetics_400_600_700",
            "ntu_rgb_d_120",
            "cmu_mocap",
            "europeana",
            "library_of_congress",
            "internet_archive",
            "wikimedia_commons_ballet",
            "smithsonian_open_access",
            "openverse",
            "coco_wholebody",
            "mpii_human_pose",
            "human3_6m",
            "amass",
            "dancetrack",
            "commissioned_adult_demonstrator_corpus",
        }
        self.assertTrue(
            required_candidates.issubset(set(ids)),
            f"Missing required candidates: {sorted(required_candidates - set(ids))}",
        )

    def test_every_entry_enforces_five_orthogonal_attributes(self) -> None:
        contract = self.register["attribute_contract"]
        valid_accessible = set(contract["actually_accessible"])
        valid_training = set(contract["training_permission_status"])
        valid_consent = set(contract["consent_minors_and_derivative_rights"]["performer_consent_status"])
        valid_minors = set(contract["consent_minors_and_derivative_rights"]["minors_exclusion_status"])
        valid_deriv = set(contract["consent_minors_and_derivative_rights"]["derivative_model_rights_status"])
        valid_tiers = set(contract["scientific_suitability"]["suitability_tier"])
        valid_usefulness = set(contract["scientific_suitability"]["practical_usefulness"])

        for entry in self.register["datasets"]:
            did = entry["id"]
            with self.subTest(dataset_id=did):
                # 1. publicly_documented
                pub = entry["publicly_documented"]
                self.assertIsInstance(pub["documented"], bool)
                self.assertIsInstance(pub["primary_urls"], list)
                self.assertTrue(str(pub["citation_or_doi"]).strip())
                self.assertTrue(str(pub["access_date"]).strip())
                if pub["documented"]:
                    self.assertGreater(len(pub["primary_urls"]), 0)

                # 2. actually_accessible
                acc = entry["actually_accessible"]
                self.assertIn(acc["status"], valid_accessible)
                self.assertTrue(str(acc["notes"]).strip())

                # 3. training_permission_status
                tp = entry["training_permission_status"]
                self.assertIn(tp["status"], valid_training)
                self.assertTrue(str(tp["license_summary"]).strip())
                self.assertTrue(
                    isinstance(tp["commercial_training_allowed"], bool)
                    or tp["commercial_training_allowed"] is None
                )

                # 4. consent_minors_and_derivative_rights
                cmd = entry["consent_minors_and_derivative_rights"]
                self.assertIn(cmd["performer_consent_status"], valid_consent)
                self.assertIn(cmd["minors_exclusion_status"], valid_minors)
                self.assertIn(cmd["derivative_model_rights_status"], valid_deriv)

                # 5. scientific_suitability
                sci = entry["scientific_suitability"]
                self.assertIn(sci["suitability_tier"], valid_tiers)
                self.assertIsInstance(sci["modalities"], list)
                self.assertGreater(len(sci["modalities"]), 0)
                self.assertTrue(str(sci["ballet_concept_coverage"]).strip())
                self.assertTrue(str(sci["label_granularity"]).strip())
                self.assertTrue(str(sci["annotation_quality"]).strip())
                self.assertIn("independent_group_count", sci)
                self.assertTrue(str(sci["camera_stage_diversity"]).strip())
                self.assertIn(sci["practical_usefulness"], valid_usefulness)

    def test_no_public_availability_inferred_as_training_or_consent_clearance(self) -> None:
        by_id = {entry["id"]: entry for entry in self.register["datasets"]}

        # Public stock/open-media platforms must not infer commercial ML training clearance.
        for non_cleared_id in (
            "wikimedia_commons_ballet",
            "library_of_congress",
            "internet_archive",
            "europeana",
            "openverse",
            "unsplash",
            "pexels",
            "pixabay",
            "ujannchor",
            "imperial_dance",
            "finedance",
            "aist_plusplus",
            "coco_wholebody",
            "amass",
        ):
            with self.subTest(dataset_id=non_cleared_id):
                entry = by_id[non_cleared_id]
                self.assertNotEqual(
                    entry["training_permission_status"]["status"],
                    "VERIFIED_CLEARED",
                )
                self.assertIs(
                    entry["training_permission_status"]["commercial_training_allowed"],
                    False,
                )

        # Copyright-cleared public collections (Smithsonian CC0, CMU MoCap) must still
        # separate performer consent / minors exclusion from copyright clearance.
        for copyright_cleared_id in ("smithsonian_open_access", "cmu_mocap"):
            entry = by_id[copyright_cleared_id]
            self.assertEqual(entry["training_permission_status"]["status"], "VERIFIED_CLEARED")
            self.assertNotEqual(
                entry["consent_minors_and_derivative_rights"]["performer_consent_status"],
                "VERIFIED",
            )
            self.assertNotEqual(
                entry["consent_minors_and_derivative_rights"]["minors_exclusion_status"],
                "VERIFIED_ADULT_ONLY",
            )
            self.assertNotEqual(
                entry["scientific_suitability"]["practical_usefulness"],
                "PRIMARY_FT1_CANDIDATE",
            )

        # Sole PRIMARY_FT1_CANDIDATE must be commissioned_adult_demonstrator_corpus,
        # and fail-closed as NOT_OBSERVED until commissioned.
        primary = [
            entry["id"]
            for entry in self.register["datasets"]
            if entry["scientific_suitability"]["practical_usefulness"] == "PRIMARY_FT1_CANDIDATE"
        ]
        self.assertEqual(primary, ["commissioned_adult_demonstrator_corpus"])
        comm = by_id["commissioned_adult_demonstrator_corpus"]
        self.assertFalse(comm["publicly_documented"]["documented"])
        self.assertEqual(comm["actually_accessible"]["status"], "NOT_OBSERVED")
        self.assertEqual(comm["training_permission_status"]["status"], "NOT_OBSERVED")

    def test_markdown_and_json_one_to_one_parity(self) -> None:
        row_re = re.compile(
            r"^\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*`(true|false)`\s*\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*/\s*`([^`]+)`\s*/\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*/\s*`([^`]+)`\s*/\s*`([^`]+)`\s*\|$",
            re.MULTILINE,
        )
        parsed_rows = row_re.findall(self.markdown)
        datasets = self.register["datasets"]
        self.assertEqual(
            len(parsed_rows),
            len(datasets),
            "Master Parity Matrix row count does not match JSON dataset count",
        )

        detail_headers = set(re.findall(r"^#### `([^`]+)` — ", self.markdown, re.MULTILINE))
        self.assertEqual(
            detail_headers,
            {entry["id"] for entry in datasets},
            "Detailed Markdown section IDs do not match JSON dataset IDs 1:1",
        )

        for row, entry in zip(parsed_rows, datasets):
            (
                did,
                cat,
                doc_str,
                acc_status,
                tp_status,
                consent_status,
                minors_status,
                deriv_status,
                tier,
                domain_match,
                usefulness,
            ) = row
            with self.subTest(dataset_id=entry["id"]):
                self.assertEqual(did, entry["id"])
                self.assertEqual(cat, entry["category"])
                self.assertEqual(doc_str == "true", entry["publicly_documented"]["documented"])
                self.assertEqual(acc_status, entry["actually_accessible"]["status"])
                self.assertEqual(tp_status, entry["training_permission_status"]["status"])
                self.assertEqual(
                    consent_status,
                    entry["consent_minors_and_derivative_rights"]["performer_consent_status"],
                )
                self.assertEqual(
                    minors_status,
                    entry["consent_minors_and_derivative_rights"]["minors_exclusion_status"],
                )
                self.assertEqual(
                    deriv_status,
                    entry["consent_minors_and_derivative_rights"]["derivative_model_rights_status"],
                )
                self.assertEqual(tier, entry["scientific_suitability"]["suitability_tier"])
                self.assertEqual(domain_match, entry["scientific_suitability"]["domain_match"])
                self.assertEqual(usefulness, entry["scientific_suitability"]["practical_usefulness"])


class TestDeliverable3BalletOntologyAndLabelStrategy(unittest.TestCase):
    """Deliverable 3 (10_* & ballet_concept_ontology_v2.json) acceptance checks."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.ontology = json.loads(
            (RESEARCH_DIR / "ballet_concept_ontology_v2.json").read_text(encoding="utf-8")
        )
        cls.markdown = (
            RESEARCH_DIR / "10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md"
        ).read_text(encoding="utf-8")

    def test_every_concept_validates_into_contract_concept_spec(self) -> None:
        self.assertEqual(self.ontology.get("schema_version"), 2)
        self.assertEqual(
            self.ontology.get("expert_validation_status"),
            "PENDING_BALLET_SME_REVIEW",
        )
        concepts = self.ontology.get("concepts")
        self.assertIsInstance(concepts, list)
        self.assertGreaterEqual(len(concepts), 28)

        seen_ids: set[str] = set()
        for raw in concepts:
            with self.subTest(concept_id=raw.get("concept_id")):
                spec = ConceptSpec(
                    concept_id=raw["concept_id"],
                    canonical_fr=raw["canonical_fr"],
                    family=raw["family"],
                    en_description=raw["en_description"],
                    tr_aliases=tuple(raw["tr_aliases"]),
                    required_visible_evidence=raw["required_visible_evidence"],
                    hard_negatives=tuple(raw["hard_negatives"]),
                )
                self.assertNotIn(spec.concept_id, seen_ids)
                seen_ids.add(spec.concept_id)
                self.assertIsInstance(raw["still_frame_sufficient"], bool)
                self.assertIn(
                    raw["experiment_scope"],
                    {"FT1_STATIC_IMAGE", "FT1_CONTROL", "FT2_DYNAMIC_VIDEO"},
                )
                self.assertTrue(str(raw["temporal_evidence_requirement"]).strip())
                self.assertTrue(str(raw["school_variation_notes"]).strip())
                self.assertTrue(str(raw["turkish_ambiguity_notes"]).strip())

    def test_reconciles_c01_to_c28_and_ballet_alias_table(self) -> None:
        concepts = self.ontology["concepts"]
        v1_covered: set[str] = set()
        for raw in concepts:
            for cid in raw.get("v1_concept_ids", []):
                v1_covered.add(cid)

        expected_c_ids = {f"C{i:02d}" for i in range(1, 29)}
        self.assertEqual(
            v1_covered,
            expected_c_ids,
            f"Missing v1 concept IDs: {sorted(expected_c_ids - v1_covered)}",
        )

        # Lazy import baselines so module-level imports stay stdlib + contracts only.
        from eg2_research.baselines import BALLET_ALIAS_TABLE

        expected_alias_concept_ids = {
            entry["concept_id"] for entry in BALLET_ALIAS_TABLE.values()
        }
        mapped_alias_ids = {
            raw["alias_table_concept_id"]
            for raw in concepts
            if raw.get("alias_table_concept_id") is not None
        }
        self.assertEqual(mapped_alias_ids, expected_alias_concept_ids)

        # Check Turkish ambiguity preservation (arabesk vs arabesque, pile vs plie).
        by_id = {raw["concept_id"]: raw for raw in concepts}
        self.assertIn("arabesk_music", by_id)
        self.assertIn("arabesk_music", by_id["arabesque"]["hard_negatives"])
        self.assertIn("pile", by_id["plie"]["tr_aliases"])

    def test_ft1_static_vs_ft2_dynamic_separation_enforced(self) -> None:
        by_id = {raw["concept_id"]: raw for raw in self.ontology["concepts"]}

        ft1_static = {
            "arabesque",
            "attitude_derriere",
            "retire",
            "plie",
            "tendu",
            "pointe_demi_pointe",
        }
        for cid in ft1_static:
            with self.subTest(static_concept=cid):
                self.assertEqual(by_id[cid]["experiment_scope"], "FT1_STATIC_IMAGE")
                self.assertIs(by_id[cid]["still_frame_sufficient"], True)

        ft2_dynamic_required = {
            "passe",
            "degage",
            "developpe",
            "grand_battement",
            "releve",
            "pirouette",
            "saute",
        }
        for cid in ft2_dynamic_required:
            with self.subTest(dynamic_concept=cid):
                self.assertEqual(by_id[cid]["experiment_scope"], "FT2_DYNAMIC_VIDEO")
                self.assertIs(by_id[cid]["still_frame_sufficient"], False)
                self.assertEqual(by_id[cid]["family"], "dynamic_motion")

        for raw in self.ontology["concepts"]:
            if raw["experiment_scope"] == "FT2_DYNAMIC_VIDEO":
                self.assertIs(raw["still_frame_sufficient"], False)
            else:
                self.assertIs(raw["still_frame_sufficient"], True)

    def test_markdown_covers_external_ontologies_o22_leakage_synthetic_and_adult_protocol(self) -> None:
        external_markers = (
            "Getty",
            "300054145",
            "ODC-By 1.0",
            "DanceOntology.owl",
            "CC-BY-4.0",
            "ABT",
            "Royal Academy of Dance",
            "Vaganova",
            "Cecchetti",
            "Gail Grant",
            "Laban Movement Analysis",
            "Benesh",
            "Schema.org",
            "NOT_OBSERVED",
        )
        for marker in external_markers:
            with self.subTest(external_ontology=marker):
                self.assertIn(marker, self.markdown)

        # O22 5-state rubric + JudgmentRecord fields + IAA
        for state in RELEVANCE_STATES:
            self.assertIn(state, self.markdown)
        for field in (
            "reviewer_id",
            "evidence_class",
            "rubric_version",
            "uncertainty",
            "adjudication_ref",
            "Cohen's kappa",
            "Krippendorff's alpha",
            "grade=None",
        ):
            self.assertIn(field, self.markdown)

        # 6-axis leakage prevention & contracts alignment
        for axis in (
            "validate_group_disjoint_splits",
            "source_id",
            "source_revision_sha256",
            "group_id",
            "performer_group_id",
            "session_id",
            "derived_from_asset_id",
        ):
            self.assertIn(axis, self.markdown)

        # Synthetic domain-shift bounds & adult demonstrator rights
        for marker in (
            "human_gold_accepted=True",
            "synthetic_only=True",
            "derived_artifact_cleared",
            "retention_deletion_ref",
            "minors_excluded=True",
            "18+",
            "GDPR",
            "EDPB Opinion 28/2024",
        ):
            self.assertIn(marker, self.markdown)

    def test_contracts_enforce_rubric_leakage_and_adult_rights_as_specified(self) -> None:
        # Confirm UNKNOWN/UNJUDGED preserves grade=None and rejects grade=0.
        with self.assertRaises(ValueError):
            JudgmentRecord(
                query_id="q1",
                sample_id="s1",
                reviewer_id="rev_1",
                relevance_state="UNKNOWN",
                grade=0,
                evidence_class="VISUALLY_OBSERVED",
                evidence_status="OBSERVED",
                synthetic_only=False,
            )

        # Confirm RightsRecord + validate_dataset_bundle(require_training_rights=True)
        # rejects missing derived_artifact_cleared or retention_deletion_ref on real bundles.
        def _sample(sid: str, split_idx: int, *, cleared: bool = True, ret_ref: str | None = "pol-v1") -> SampleRecord:
            return SampleRecord(
                sample_id=sid,
                source_id=f"src_{split_idx}",
                source_revision_sha256=f"{split_idx:064x}",
                group_id=f"grp_{split_idx}",
                performer_group_id=f"perf_{split_idx}",
                session_id=f"sess_{split_idx}",
                derived_from_asset_id=None,
                modality="image",
                temporal=None,
                rights=RightsRecord(
                    rights_cleared=True,
                    training_cleared=True,
                    cloud_transfer_cleared=False,
                    minors_excluded=True,
                    license_or_grant_ref="adult-demo-grant-v1",
                    pii_redacted=True,
                    derived_artifact_cleared=cleared,
                    retention_deletion_ref=ret_ref,
                ),
                synthetic_only=False,
            )

        samples = (
            _sample("s_train", 1, cleared=True, ret_ref=None),
            _sample("s_val", 2, cleared=True, ret_ref="pol-v1"),
            _sample("s_test", 3, cleared=True, ret_ref="pol-v1"),
        )
        splits = {"s_train": "train", "s_val": "val", "s_test": "test"}
        self.assertEqual(validate_group_disjoint_splits(samples, splits), splits)

        from eg2_research.contracts import DatasetBundle

        bundle = DatasetBundle(
            bundle_id="adult-check",
            samples=samples,
            concepts=(),
            queries=(),
            judgments=(),
            triplets=(),
            split_by_sample_id=splits,
            synthetic_only=False,
            human_gold_accepted=False,
        )
        report = validate_dataset_bundle(bundle, require_training_rights=True)
        self.assertFalse(report.valid)
        self.assertIn("RETENTION_DELETION_REF_MISSING:s_train", report.errors)
        self.assertIn("VISUALLY_OBSERVED", EVIDENCE_CLASSES)


class TestDeliverable4FT1Proposal(unittest.TestCase):
    """Deliverable 4 (11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md) acceptance checks."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.text = (
            RESEARCH_DIR / "11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md"
        ).read_text(encoding="utf-8")

    def test_proposal_only_status_and_upstream_ft0_prereq(self) -> None:
        self.assertIn("PROPOSAL_ONLY_NOT_EXECUTED", self.text)
        self.assertIn("Zero FT1 training executed", self.text)
        self.assertIn(
            "FT0_PASS — COMPOSITE_EVIDENCE_WITH_POST_HOC_CHECKPOINT_VERIFICATION",
            self.text,
        )

    def test_arms_b0_b1_r0_ft1_and_space_isolation_covered(self) -> None:
        for marker in (
            "BASELINE_COMPARISON_DESIGN",
            "`B0`",
            "`B1`",
            "`R0`",
            "`FT1`",
            "expand_query_variants",
            "LexicalSidecarIndex",
            "rrf_fuse",
            "FrozenVectorReranker",
            "SentenceTransformer",
            "MultipleNegativesRankingLoss",
            "validate_mnrl_batches",
            "MNRL_IN_BATCH_CONCEPT_COLLISION",
            "SpaceBinding",
            "adapted_isolated",
            "assert_space_isolated",
        ):
            with self.subTest(arm_marker=marker):
                self.assertIn(marker, self.text)

    def test_predeclared_thresholds_and_power_justification(self) -> None:
        for marker in (
            "PredeclaredThresholds",
            "min_strict_p_at_5_gain",
            "max_broad_p_at_5_regression",
            "owner_approved_ref",
            "require_powered_groups=True",
            "group_bootstrap_ci",
            "UNDERPOWERED_EXPLORATORY",
            "UNDERPOWERED_EXPLORATORY_BLOCKS_PROMOTION",
            "n_groups < 10",
            "6 × 30 = 180",
            "36",
            r"\pm 40.0\%",
            r"\pm 25\%",
            "Tier 2",
        ):
            with self.subTest(power_marker=marker):
                self.assertIn(marker, self.text)

    def test_trainable_strategies_modality_retention_rights_and_stop_conditions(self) -> None:
        for marker in (
            "`S1`",
            "`S2`",
            "`S3`",
            "`S4a`",
            "`S4b`",
            "vision_config",
            "text_config",
            "audio_config",
            "audio_config=None",
            "base_encoder_restoration_plan",
            "resolve_checkpoint_tensor_keys",
            "validate_dataset_bundle",
            "require_training_rights=True",
            "derived_artifact_cleared",
            "retention_deletion_ref",
            "minors_excluded",
            "commissioned_adult_demonstrator_corpus",
            "push_to_hub = False",
            'report_to = "none"',
            "fp16=False",
            "SplitLeakageError",
            "Stop Conditions",
        ):
            with self.subTest(strategy_marker=marker):
                self.assertIn(marker, self.text)


if __name__ == "__main__":
    unittest.main()
