from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from remaining_work_materialized_base import (  # noqa: E402
    A03_OVERLAY,
    A03_PROFILE_ID,
    A03_RECORD,
    is_materialized_base_candidate,
    validate_materialized_base,
)


def test_a03_profile_requires_exact_task_and_overlay_binding() -> None:
    overlay = {"task_id": "H3-A03", "profile_id": A03_PROFILE_ID}

    assert is_materialized_base_candidate("H3-A03", overlay, overlay_ref=A03_OVERLAY)
    assert not is_materialized_base_candidate("H3-A03", overlay, overlay_ref="other.json")
    assert not is_materialized_base_candidate("H3-A04", overlay, overlay_ref=A03_OVERLAY)


def test_a03_profile_rejects_missing_record_before_git_admission(tmp_path: Path) -> None:
    overlay = {
        "task_id": "H3-A03",
        "profile_id": A03_PROFILE_ID,
        "profile_version": "1.0.1",
        "controller_base_sha": "1" * 40,
        "dependency_heads": {"H3-A02": "49b62f27fa70f499fac3cab3c3c9dded1054bd2a"},
        "materialization_commit": "2" * 40,
        "base_sha": "2" * 40,
        "generated_at_head": "0" * 40,
        "dependency_materialization_reconciliation_ref": {
            "path": A03_RECORD,
            "sha256": "0" * 64,
        },
    }

    assert validate_materialized_base(
        tmp_path,
        "H3-A03",
        {"dependencies": [{"node_id": "H3-A02", "kind": "HARD_BUILD_DEPENDENCY"}]},
        overlay,
        current_controller_sha="1" * 40,
        generated_at_head="0" * 40,
        overlay_ref=A03_OVERLAY,
    ) == "materialized_base_reconciliation_unavailable"
