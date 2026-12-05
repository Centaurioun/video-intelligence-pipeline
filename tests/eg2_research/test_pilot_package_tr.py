"""Acceptance tests for Milestone M2 (Turkish SME / Capture / Annotation Package)."""
from __future__ import annotations

import csv
from pathlib import Path
import unittest

from eg2_research.contracts import (
    EVIDENCE_CLASSES,
    EVIDENCE_STATUSES,
    RELEVANCE_STATES,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
RESEARCH_DIR = REPO_ROOT / "docs" / "research" / "eg2-multimodal-research-2026-12-04"
PILOT_DIR = RESEARCH_DIR / "pilot_package"
TR_DIR = PILOT_DIR / "tr"
FORBIDDEN_USER_HOME_PREFIX = "/" + "Users/"

TR_FILES = (
    "00_STAGE_1A_TR_GENEL_BAKIS_VE_KILAVUZ.md",
    "01_bale_uzmani_kavram_inceleme_formu_tr.md",
    "02_performans_cekim_ve_onay_kontrol_listesi_tr.md",
    "03_poz_bazli_cekim_listesi_tr.md",
    "04_pozitif_ve_zor_negatif_degerlendirme_matrisi_tr.md",
    "05_etiketleme_ve_hakem_kilavuzu_tr.md",
    "06_varlik_haklari_ve_egitim_izni_kilavuzu_tr.md",
)

STATIC_POSES = (
    "arabesque",
    "attitude_derriere",
    "retire",
    "plie",
    "tendu",
    "pointe_demi_pointe",
)

BALLET_SCHOOLS = ("Vaganova", "RAD", "Cecchetti", "French", "ABT")


class TestTurkishPilotPackageHygiene(unittest.TestCase):
    """Verify all 7 Turkish deliverables exist, are non-empty, and have zero user-home literals."""

    def test_all_seven_tr_files_exist_and_have_no_user_home_literals(self) -> None:
        self.assertTrue(TR_DIR.is_dir(), f"Missing Turkish pilot directory: {TR_DIR}")
        for filename in TR_FILES:
            path = TR_DIR / filename
            with self.subTest(file=filename):
                self.assertTrue(path.is_file(), f"Missing Turkish pilot file: {path}")
                content = path.read_text(encoding="utf-8")
                self.assertGreater(len(content.strip()), 0, f"Empty Turkish pilot file: {path}")
                self.assertNotIn(
                    FORBIDDEN_USER_HOME_PREFIX,
                    content,
                    f"Hardcoded user-home literal found in {filename}",
                )

        self_content = Path(__file__).read_text(encoding="utf-8")
        self.assertNotIn(FORBIDDEN_USER_HOME_PREFIX, self_content)


class TestTurkishPilotPackageGuardrailsAndDomain(unittest.TestCase):
    """Verify Gate G1 closed, domain fidelity, Turkish disambiguation, and canonical enums."""

    def _read_tr(self, filename: str) -> str:
        return (TR_DIR / filename).read_text(encoding="utf-8")

    def test_00_overview_enforces_gate_g1_closed_and_stage_1a_vs_p3(self) -> None:
        overview = self._read_tr("00_STAGE_1A_TR_GENEL_BAKIS_VE_KILAVUZ.md")
        self.assertIn("GATE_G1_CLOSED", overview)
        self.assertIn("Stage 1A", overview)
        self.assertIn("12–15", overview)
        self.assertIn("72–120", overview)
        self.assertIn("P3", overview)
        self.assertIn("RETENTION-POLICY-V1", overview)
        for filename in TR_FILES:
            self.assertIn(filename, overview)

    def test_01_sme_worksheet_covers_poses_schools_exclusions_tr_traps_and_signoff(self) -> None:
        sme = self._read_tr("01_bale_uzmani_kavram_inceleme_formu_tr.md")
        self.assertIn("GATE_G1_CLOSED", sme)
        self.assertIn("PENDING_BALLET_SME_REVIEW", sme)

        for pose in STATIC_POSES:
            self.assertIn(pose, sme)
        for school in BALLET_SCHOOLS:
            self.assertIn(school, sme)

        sme_lower = sme.lower()
        for exclusion in ("passé", "relevé", "dégagé", "pirouette", "sauté", "développé"):
            self.assertIn(exclusion, sme_lower)

        for tr_term in ("arabesk", "pile", "puant", "yarım puant", "bar çalışması"):
            self.assertIn(tr_term, sme_lower)

        for disposition in (
            "APPROVED_AS_WRITTEN",
            "APPROVED_WITH_EDITS",
            "REVISION_REQUIRED",
        ):
            self.assertIn(disposition, sme)

    def test_02_capture_checklist_enforces_18_plus_no_id_copy_consent_and_opaque_ids(self) -> None:
        capture = self._read_tr("02_performans_cekim_ve_onay_kontrol_listesi_tr.md")
        self.assertIn("GATE_G1_CLOSED", capture)
        self.assertIn("18+", capture)
        self.assertIn("KVKK", capture)
        self.assertIn("GDPR", capture)
        self.assertIn("RETENTION-POLICY-V1", capture)
        self.assertIn("SHA-256", capture)

        capture_lower = capture.lower()
        self.assertIn("kimlik fotoğrafı", capture_lower)
        self.assertIn("saklanmaz", capture_lower)
        self.assertIn("ayna", capture_lower)
        self.assertIn("zemin", capture_lower)

        for field_id in (
            "performer_group_id",
            "session_id",
            "group_id",
            "cloud_transfer_cleared",
            "derived_artifact_cleared",
            "retention_deletion_ref",
            "source_revision_sha256",
            "derived_from_asset_id",
            "HOLD_EVAL_ONLY_NO_TRAINING",
        ):
            self.assertIn(field_id, capture)

    def test_03_shot_list_covers_poses_controls_angles_and_hard_negatives(self) -> None:
        shot_list = self._read_tr("03_poz_bazli_cekim_listesi_tr.md")
        self.assertIn("GATE_G1_CLOSED", shot_list)
        for pose in STATIC_POSES:
            self.assertIn(pose, shot_list)
        for control in (
            "studio_de_danse",
            "barre_practice",
            "tutu",
            "theatre",
            "danse_non_ballet",
            "aucun_indice_de_ballet",
        ):
            self.assertIn(control, shot_list)
        for angle in ("90°", "45°", "0°"):
            self.assertIn(angle, shot_list)
        self.assertIn("P3", shot_list)

    def test_04_matrix_covers_poses_controls_and_unknown_blank_grade_rule(self) -> None:
        matrix = self._read_tr("04_pozitif_ve_zor_negatif_degerlendirme_matrisi_tr.md")
        for pose in STATIC_POSES:
            self.assertIn(pose, matrix)
        for control in (
            "studio_de_danse",
            "theatre",
            "tutu",
            "barre_practice",
            "danse_non_ballet",
            "arabesk_music",
        ):
            self.assertIn(control, matrix)
        for state in RELEVANCE_STATES:
            self.assertIn(state, matrix)
        matrix_lower = matrix.lower()
        self.assertIn("boş", matrix_lower)
        self.assertIn("asla `0`", matrix_lower)

    def test_05_annotation_guide_matches_csv_headers_enums_and_iaa(self) -> None:
        guide = self._read_tr("05_etiketleme_ve_hakem_kilavuzu_tr.md")
        self.assertIn("GATE_G1_CLOSED", guide)

        csv_path = PILOT_DIR / "05_annotation_and_adjudication_template.csv"
        with csv_path.open("r", encoding="utf-8", newline="") as handle:
            headers = csv.DictReader(handle).fieldnames or []
        for header in headers:
            self.assertIn(header, guide)

        for state in RELEVANCE_STATES:
            self.assertIn(state, guide)
        for ev_class in EVIDENCE_CLASSES:
            self.assertIn(ev_class, guide)
        for ev_status in ("OBSERVED", "NOT_OBSERVED"):
            self.assertIn(ev_status, guide)
            self.assertIn(ev_status, EVIDENCE_STATUSES)

        self.assertIn("kappa >= 0.75", guide)
        self.assertIn("alpha >= 0.75", guide)
        self.assertIn("adjudication_ref", guide)
        self.assertIn("boş", guide.lower())

    def test_06_rights_guide_matches_csv_headers_and_dispositions(self) -> None:
        guide = self._read_tr("06_varlik_haklari_ve_egitim_izni_kilavuzu_tr.md")
        self.assertIn("GATE_G1_CLOSED", guide)

        csv_path = PILOT_DIR / "06_asset_rights_and_training_permission_checklist.csv"
        with csv_path.open("r", encoding="utf-8", newline="") as handle:
            headers = csv.DictReader(handle).fieldnames or []
        for header in headers:
            if header not in {"notes"}:
                self.assertIn(header, guide)

        for status in (
            "CLEARED_LOCAL_ONLY",
            "CLEARED_LOCAL_AND_CLOUD",
            "HOLD_EVAL_ONLY_NO_TRAINING",
            "CLEARED_CONTROL_ONLY",
        ):
            self.assertIn(status, guide)

        self.assertIn("RETENTION-POLICY-V1", guide)
        self.assertIn("KVKK", guide)
        self.assertIn("GDPR", guide)
        self.assertIn("18+", guide)


if __name__ == "__main__":
    unittest.main()
