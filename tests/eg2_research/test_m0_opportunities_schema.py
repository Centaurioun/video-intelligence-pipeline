"""Acceptance tests for M0 reconciliation, reuse audit, and O01-O28 schema."""
from __future__ import annotations

import json
from pathlib import Path
import re
import unittest


REPO_ROOT = Path(__file__).resolve().parents[2]
M0_DIR = REPO_ROOT / "docs" / "research" / "eg2-multimodal-research-2026-12-04"


class TestM0ArtifactsAndOpportunitiesSchema(unittest.TestCase):
    """Verify M0 deliverables, O01-O28 register schema, and R3.1 missing-doc flags."""

    def test_required_m0_markdown_artifacts_exist(self) -> None:
        expected = [
            "00_RECONCILIATION_AND_REUSE_AUDIT.md",
            "01_WORKSTREAMS_A_TO_F_CRITIQUE.md",
            "02_OPPORTUNITIES_O01_TO_O28_REGISTER.md",
            "opportunities_o01_o28.json",
            "03_M0_TO_M4_ROADMAP_AND_BOUNDARIES.md",
            "04_HANDOFF_AND_PROGRESS.md",
        ]
        for filename in expected:
            path = M0_DIR / filename
            self.assertTrue(path.is_file(), f"Missing M0 deliverable: {path}")
            self.assertGreater(path.stat().st_size, 0, f"Empty M0 deliverable: {path}")

    def test_reconciliation_audit_flags_missing_r3_1_docs(self) -> None:
        audit_text = (M0_DIR / "00_RECONCILIATION_AND_REUSE_AUDIT.md").read_text(encoding="utf-8")
        self.assertIn("R3.1-finetuning-decision-package.md", audit_text)
        self.assertIn("R3.1-FT0-authorization-checklist.md", audit_text)
        self.assertIn("UNAVAILABLE_LOCALLY", audit_text)

    def test_opportunities_o01_o28_json_schema_and_order(self) -> None:
        payload = json.loads((M0_DIR / "opportunities_o01_o28.json").read_text(encoding="utf-8"))
        self.assertIsInstance(payload, dict)
        self.assertEqual(payload.get("schema_version"), 1)
        self.assertIsInstance(payload.get("generated_date"), str)
        self.assertTrue(payload["generated_date"])

        opportunities = payload.get("opportunities")
        self.assertIsInstance(opportunities, list)
        self.assertEqual(len(opportunities), 28)

        expected_ids = [f"O{i:02d}" for i in range(1, 29)]
        actual_ids = [item.get("id") for item in opportunities]
        self.assertEqual(actual_ids, expected_ids)

        valid_classifications = {"REUSE", "ADAPT", "BUILD", "EXPERIMENT", "DEFER"}
        valid_tiers = {"P1", "P1R", "P2", "P3"}
        valid_costs = {"LOW_CPU", "LOCAL_MPS", "COLAB_GPU_BF16", "HIGH_ARCHIVE_SCALE", "HUMAN_ANNOTATION"}
        valid_milestones = {"M1", "M2", "M3", "M4", "DEFER"}
        required_keys = {
            "id",
            "title",
            "priority_tier",
            "classification",
            "repo_state_cross_check",
            "reusable_surfaces",
            "dependencies",
            "expected_value",
            "failure_criteria",
            "resource_cost_class",
            "target_milestone",
        }

        register_md = (M0_DIR / "02_OPPORTUNITIES_O01_TO_O28_REGISTER.md").read_text(encoding="utf-8")
        for opp in opportunities:
            self.assertTrue(required_keys.issubset(opp.keys()), f"Missing keys in {opp.get('id')}")
            self.assertIn(opp["classification"], valid_classifications)
            self.assertIn(opp["priority_tier"], valid_tiers)
            self.assertIn(opp["resource_cost_class"], valid_costs)
            self.assertIn(opp["target_milestone"], valid_milestones)
            self.assertIsInstance(opp["title"], str)
            self.assertTrue(opp["title"].strip())
            self.assertIsInstance(opp["reusable_surfaces"], list)
            self.assertIsInstance(opp["dependencies"], list)
            self.assertTrue(str(opp["repo_state_cross_check"]).strip())
            self.assertTrue(str(opp["expected_value"]).strip())
            self.assertTrue(str(opp["failure_criteria"]).strip())
            self.assertIn(opp["id"], register_md)

    def test_opportunities_markdown_and_json_strict_parity(self) -> None:
        payload = json.loads((M0_DIR / "opportunities_o01_o28.json").read_text(encoding="utf-8"))
        register_md = (M0_DIR / "02_OPPORTUNITIES_O01_TO_O28_REGISTER.md").read_text(encoding="utf-8")

        def _norm(text: str) -> str:
            return " ".join(text.replace("`", "").split())

        section_re = re.compile(
            r"^### `(O\d{2})` — (.+?)\n"
            r"- \*\*Priority / Classification / Milestone / Cost:\*\* `([^`]+)` \| `([^`]+)` \| `([^`]+)` \| `([^`]+)`\n"
            r".*?"
            r"^- \*\*Expected Value:\*\* (.+?)\n"
            r"^- \*\*Failure Criteria:\*\* (.+?)$",
            re.MULTILINE | re.DOTALL,
        )
        sections = section_re.findall(register_md)
        self.assertEqual(len(sections), 28, "Expected 28 O01-O28 sections in Markdown register")

        for parsed, opp in zip(sections, payload["opportunities"]):
            oid, title, prio, cls, _ms, _cost, expected_val, failure_crit = parsed
            with self.subTest(opportunity=opp["id"]):
                self.assertEqual(oid, opp["id"])
                self.assertEqual(_norm(title), _norm(opp["title"]))
                self.assertEqual(prio, opp["priority_tier"])
                self.assertEqual(cls, opp["classification"])
                self.assertEqual(_norm(expected_val), _norm(opp["expected_value"]))
                self.assertEqual(_norm(failure_crit), _norm(opp["failure_criteria"]))


if __name__ == "__main__":
    unittest.main()
