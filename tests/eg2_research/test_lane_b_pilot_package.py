"""Acceptance tests for Milestone M-LaneB-Pilot (17_* and pilot_package/*)."""
from __future__ import annotations

import csv
import json
from pathlib import Path
import unittest

from eg2_research.cli import load_dataset_bundle_json
from eg2_research.contracts import (
    EVIDENCE_CLASSES,
    EVIDENCE_STATUSES,
    RELEVANCE_STATES,
    SPLIT_NAMES,
    validate_dataset_bundle,
    validate_group_disjoint_splits,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
RESEARCH_DIR = REPO_ROOT / "docs" / "research" / "eg2-multimodal-research-2026-12-04"
PILOT_DIR = RESEARCH_DIR / "pilot_package"
FORBIDDEN_USER_HOME_PREFIX = "/" + "Users/"

PILOT_FILES = (
    "01_ballet_sme_concept_review_worksheet.md",
    "02_performer_capture_checklist.md",
    "03_pose_by_pose_shot_list.md",
    "04_positive_and_hard_negative_matrix.md",
    "05_annotation_and_adjudication_template.csv",
    "06_asset_rights_and_training_permission_checklist.csv",
    "07_pilot_dataset_manifest_template.json",
    "08_capture_and_annotation_workload_estimate.md",
    "source_reconsideration_matrix.json",
)


class TestLaneBPilotHygiene(unittest.TestCase):
    """Verify 17_* and all 9 pilot_package/* files exist and contain zero user-home paths."""

    def test_all_deliverables_exist_and_have_no_user_home_literals(self) -> None:
        master_doc = RESEARCH_DIR / "17_LANE_B_PRACTICAL_FT1_PILOT_PACKAGE.md"
        self.assertTrue(master_doc.is_file(), f"Missing master doc: {master_doc}")
        master_text = master_doc.read_text(encoding="utf-8")
        self.assertGreater(len(master_text.strip()), 0)
        self.assertNotIn(FORBIDDEN_USER_HOME_PREFIX, master_text)

        self.assertTrue(PILOT_DIR.is_dir(), f"Missing pilot_package dir: {PILOT_DIR}")
        for filename in PILOT_FILES:
            path = PILOT_DIR / filename
            with self.subTest(file=filename):
                self.assertTrue(path.is_file(), f"Missing pilot file: {path}")
                content = path.read_text(encoding="utf-8")
                self.assertGreater(len(content.strip()), 0, f"Empty pilot file: {path}")
                self.assertNotIn(
                    FORBIDDEN_USER_HOME_PREFIX,
                    content,
                    f"Hardcoded user-home literal found in {filename}",
                )

        self_content = Path(__file__).read_text(encoding="utf-8")
        self.assertNotIn(FORBIDDEN_USER_HOME_PREFIX, self_content)


class TestLaneBPilotTemplatesAndMatrices(unittest.TestCase):
    """Verify 1:1 schema fidelity for CSVs, reconsideration JSON, and manifest JSON."""

    def test_05_annotation_template_csv_schema_and_unknown_blank_grade(self) -> None:
        csv_path = PILOT_DIR / "05_annotation_and_adjudication_template.csv"
        with csv_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            expected_headers = [
                "query_id",
                "sample_id",
                "reviewer_id",
                "relevance_state",
                "grade",
                "evidence_class",
                "evidence_status",
                "rubric_version",
                "uncertainty",
                "adjudication_ref",
                "reviewer_notes",
            ]
            self.assertEqual(reader.fieldnames, expected_headers)
            rows = list(reader)

        self.assertGreaterEqual(len(rows), 5)
        states_seen = {row["relevance_state"] for row in rows}
        self.assertEqual(states_seen, set(RELEVANCE_STATES))

        for row in rows:
            with self.subTest(query_id=row["query_id"], sample_id=row["sample_id"]):
                self.assertNotIn("/", row["sample_id"])
                self.assertNotIn("\\", row["sample_id"])
                self.assertIn(row["relevance_state"], RELEVANCE_STATES)
                self.assertIn(row["evidence_class"], EVIDENCE_CLASSES)
                self.assertIn(row["evidence_status"], EVIDENCE_STATUSES)
                self.assertTrue(row["rubric_version"].strip())
                if row["relevance_state"] in {"UNKNOWN", "UNJUDGED"}:
                    self.assertEqual(
                        row["grade"],
                        "",
                        f"{row['relevance_state']} must leave grade blank",
                    )
                else:
                    self.assertIn(row["grade"], {"0", "1", "2", "3"})

    def test_06_rights_checklist_csv_covers_four_axes_and_rights_record_fields(self) -> None:
        csv_path = PILOT_DIR / "06_asset_rights_and_training_permission_checklist.csv"
        with csv_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            headers = reader.fieldnames or []
            rows = list(reader)

        required_rights_record_cols = {
            "rights_cleared",
            "training_cleared",
            "cloud_transfer_cleared",
            "minors_excluded",
            "license_or_grant_ref",
            "pii_redacted",
            "derived_artifact_cleared",
            "retention_deletion_ref",
        }
        required_four_axis_cols = {
            "copyright_license_ref",
            "performer_consent_verified",
            "consent_doc_ref",
            "age_verified_18_plus",
            "gdpr_art9_consent",
            "disposition_status",
        }
        self.assertTrue(required_rights_record_cols.issubset(set(headers)))
        self.assertTrue(required_four_axis_cols.issubset(set(headers)))
        self.assertGreaterEqual(len(rows), 3)

        bool_cols = (
            "rights_cleared",
            "training_cleared",
            "performer_consent_verified",
            "age_verified_18_plus",
            "minors_excluded",
            "gdpr_art9_consent",
            "cloud_transfer_cleared",
            "pii_redacted",
            "derived_artifact_cleared",
        )
        for row in rows:
            with self.subTest(sample_id=row["sample_id"]):
                self.assertNotIn("/", row["sample_id"])
                for bcol in bool_cols:
                    self.assertIn(row[bcol], {"true", "false"})
                self.assertTrue(row["retention_deletion_ref"].strip())
                self.assertTrue(row["license_or_grant_ref"].strip())

    def test_source_reconsideration_matrix_covers_all_41_sources_and_4_dimensions(self) -> None:
        register = json.loads(
            (RESEARCH_DIR / "dataset_suitability_register.json").read_text(encoding="utf-8")
        )
        matrix = json.loads(
            (PILOT_DIR / "source_reconsideration_matrix.json").read_text(encoding="utf-8")
        )

        register_ids = [entry["id"] for entry in register["datasets"]]
        self.assertEqual(len(register_ids), 41)

        sources = matrix["sources"]
        matrix_ids = [entry["id"] for entry in sources]
        self.assertEqual(len(matrix_ids), 41)
        self.assertEqual(len(set(matrix_ids)), 41)
        self.assertEqual(set(matrix_ids), set(register_ids))

        required_dims = {
            "copyright_permission",
            "performer_consent",
            "privacy_biometric_requirements",
            "project_specific_policy",
        }
        valid_dispositions = set(matrix["disposition_taxonomy"])
        self.assertEqual(
            valid_dispositions,
            {
                "PRIMARY_COMMISSIONED_PATH",
                "BILATERAL_OUTREACH_CANDIDATE",
                "ASSET_LEVEL_NON_IDENTIFIABLE_CONTROL_AUDIT",
                "CATEGORICALLY_DISQUALIFIED",
            },
        )

        primary_ids = []
        by_id = {}
        for item in sources:
            by_id[item["id"]] = item
            with self.subTest(source_id=item["id"]):
                self.assertIn(item["reconsideration_disposition"], valid_dispositions)
                dims = item["four_dimensions"]
                self.assertEqual(set(dims.keys()), required_dims)
                for dim_name, dim_val in dims.items():
                    self.assertIsInstance(dim_val, dict, f"{item['id']}.{dim_name} must be object")
                    self.assertTrue(str(dim_val.get("detail", "")).strip())
                self.assertTrue(str(item["realistic_subset_or_outreach_path"]).strip())
                if item["reconsideration_disposition"] == "PRIMARY_COMMISSIONED_PATH":
                    primary_ids.append(item["id"])

        self.assertEqual(primary_ids, ["commissioned_adult_demonstrator_corpus"])

        # ToS-barred scraping platforms must stay categorically disqualified.
        for barred_id in (
            "unsplash",
            "pexels",
            "pixabay",
            "openverse",
            "jacobs_pillow_dance_interactive",
        ):
            self.assertEqual(
                by_id[barred_id]["reconsideration_disposition"],
                "CATEGORICALLY_DISQUALIFIED",
            )

        # Bilateral & non-identifiable control pathways explicitly distinguished.
        self.assertEqual(
            by_id["ujannchor"]["reconsideration_disposition"],
            "BILATERAL_OUTREACH_CANDIDATE",
        )
        self.assertEqual(
            by_id["wikimedia_commons_ballet"]["reconsideration_disposition"],
            "ASSET_LEVEL_NON_IDENTIFIABLE_CONTROL_AUDIT",
        )
        self.assertEqual(
            by_id["smithsonian_open_access"]["reconsideration_disposition"],
            "ASSET_LEVEL_NON_IDENTIFIABLE_CONTROL_AUDIT",
        )

    def test_07_manifest_template_loads_via_cli_and_validates_with_training_rights(self) -> None:
        manifest_path = PILOT_DIR / "07_pilot_dataset_manifest_template.json"
        bundle = load_dataset_bundle_json(manifest_path)

        self.assertTrue(bundle.synthetic_only)
        self.assertFalse(bundle.human_gold_accepted)

        # All 6 FT1 static poses must be present in ConceptSpec tuple.
        concept_ids = {c.concept_id for c in bundle.concepts}
        self.assertTrue(
            {
                "arabesque",
                "attitude_derriere",
                "retire",
                "plie",
                "tendu",
                "pointe_demi_pointe",
            }.issubset(concept_ids)
        )

        # Verify 6-axis disjoint splits and full bundle validation with training rights.
        validated_splits = validate_group_disjoint_splits(
            bundle.samples, bundle.split_by_sample_id, required_splits=SPLIT_NAMES
        )
        self.assertEqual(set(validated_splits.values()), set(SPLIT_NAMES))

        report = validate_dataset_bundle(bundle, require_training_rights=True)
        self.assertTrue(report.valid, f"Manifest validation failed: {report.errors}")
        self.assertEqual(report.errors, ())

        # Verify Stage-1A test-only split validation helper pattern also passes on test subset.
        test_samples = tuple(
            s for s in bundle.samples if bundle.split_by_sample_id[s.sample_id] == "test"
        )
        test_splits = {s.sample_id: "test" for s in test_samples}
        self.assertEqual(
            validate_group_disjoint_splits(
                test_samples, test_splits, required_splits=frozenset({"test"})
            ),
            test_splits,
        )


class TestLaneBPilotDocsConsistency(unittest.TestCase):
    """Verify non-engineer usability markers and reconciled Stage 1A/1B/Tier 2 math."""

    def test_master_doc_and_workload_estimate_reconcile_stages_and_caveats(self) -> None:
        master = (RESEARCH_DIR / "17_LANE_B_PRACTICAL_FT1_PILOT_PACKAGE.md").read_text(
            encoding="utf-8"
        )
        workload = (PILOT_DIR / "08_capture_and_annotation_workload_estimate.md").read_text(
            encoding="utf-8"
        )

        for text in (master, workload):
            self.assertIn("Stage 1A", text)
            self.assertIn("12–15", text)
            self.assertIn("Stage 1B / Tier 1", text)
            self.assertIn("44–48", text)
            self.assertIn("Tier 2", text)
            self.assertIn("105–145", text)
            self.assertIn("ASSUMED_PLANNING_ESTIMATE", text)
            self.assertIn("NOT_OBSERVED", text)

        self.assertIn("required_splits=frozenset({\"test\"})", master)
        self.assertIn("validate_dataset_bundle", master)
        self.assertIn("kappa >= 0.75", master)
        self.assertIn("alpha >= 0.75", master)

    def test_operational_markdown_docs_cover_core_concepts_and_safety_rules(self) -> None:
        sme = (PILOT_DIR / "01_ballet_sme_concept_review_worksheet.md").read_text(
            encoding="utf-8"
        )
        capture = (PILOT_DIR / "02_performer_capture_checklist.md").read_text(
            encoding="utf-8"
        )
        shot_list = (PILOT_DIR / "03_pose_by_pose_shot_list.md").read_text(
            encoding="utf-8"
        )
        matrix = (PILOT_DIR / "04_positive_and_hard_negative_matrix.md").read_text(
            encoding="utf-8"
        )

        for concept_id in (
            "arabesque",
            "attitude_derriere",
            "retire",
            "plie",
            "tendu",
            "pointe_demi_pointe",
        ):
            self.assertIn(concept_id, sme)
            self.assertIn(concept_id, shot_list)
            self.assertIn(concept_id, matrix)

        self.assertIn("PENDING_BALLET_SME_REVIEW", sme)
        self.assertIn("Vaganova", sme)
        self.assertIn("RAD", sme)
        self.assertIn("Cecchetti", sme)
        self.assertIn("arabesk", sme)

        self.assertIn("18+", capture)
        self.assertIn("performer_group_id", capture)
        self.assertIn("session_id", capture)
        self.assertIn("cloud_transfer_cleared", capture)

        self.assertIn("UNKNOWN", matrix)
        self.assertIn("STRICT", matrix)
        self.assertIn("BROAD_ONLY", matrix)
        self.assertIn("IRRELEVANT", matrix)


if __name__ == "__main__":
    unittest.main()
