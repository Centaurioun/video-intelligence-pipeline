"""Unique, complete inventory checks for the plan-owned interface manifest."""
from pathlib import Path

from gate0.feasibility.macos_stage_b_evidence_constants import (
    load_plan_contract,
    verify_approved_plan_identity,
)
from tests.gate0.unit.evidence_dag_interface_manifest import INTERFACE_MANIFEST


_REPOSITORY = Path(__file__).resolve().parents[3]
_PLAN_PATH = _REPOSITORY / (
    "docs/superpowers/plans/"
    "2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md"
)
_APPROVED_PLAN_BLOB = "aad90adfedd616eee25b8302ce4f937130462bd6"
_SUCCESSOR_DATACLASS_ADDITIONS = {
    "CodeDirectoryIdentity",
    "N4ASealHandoff",
    "VerifiedSignedImageProjectionSource",
}


def test_plan_owned_interface_manifest_is_unique_and_complete():
    assert verify_approved_plan_identity(
        _REPOSITORY, _PLAN_PATH, _APPROVED_PLAN_BLOB,
    )
    plan = load_plan_contract(_PLAN_PATH)

    for section in ("enums", "dataclasses", "callables", "protocols"):
        planned_names = [row["name"] for row in plan.sections[section]]
        manifest_names = [row["name"] for row in INTERFACE_MANIFEST[section]]
        assert len(manifest_names) == len(set(manifest_names)), (
            f"{section} manifest contains duplicate declarations"
        )

        expected_names = set(planned_names)
        if section == "dataclasses":
            expected_names.update(_SUCCESSOR_DATACLASS_ADDITIONS)
        assert set(manifest_names) == expected_names, (
            f"{section} manifest is incomplete or contains unplanned declarations"
        )
