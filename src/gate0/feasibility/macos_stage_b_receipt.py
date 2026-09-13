"""Assembly of the evidence-only Stage-B app-sandbox receipt.

This module deliberately has no probe, signing, network, or filesystem side
effects.  It combines already-observed evidence and rejects incomplete input;
it never supplies a security-positive default.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .macos_stage_b_contract import (
    CERTIFIED_STAGE_A_CANDIDATE_SHA,
    STAGE_B_BACKEND_ID,
    STAGE_B_SCHEMA_VERSION,
    validate_stage_b_receipt,
)

REQUIRED_EVIDENCE = frozenset({
    "bundle", "signing", "entitlements", "runtime_identity", "model", "ffmpeg",
    "filesystem", "network", "child_inheritance", "lifecycle", "repeatability",
    "prohibited_actions",
})


def assemble_stage_b_receipt(*, run_id: str, evidence: Mapping[str, Any],
                             status: str = "SUCCEEDED",
                             certified_stage_a_candidate_sha: str = CERTIFIED_STAGE_A_CANDIDATE_SHA) -> dict[str, Any]:
    """Build and validate a detached receipt from explicit observations.

    ``evidence`` must contain every section, including empty-but-observed
    sections.  Missing sections are rejected rather than interpreted as safe.
    """
    if not isinstance(run_id, str) or not run_id:
        raise ValueError("RUN_ID_REQUIRED")
    if not isinstance(evidence, Mapping):
        raise ValueError("EVIDENCE_MUST_BE_OBJECT")
    missing = REQUIRED_EVIDENCE - set(evidence)
    if missing:
        raise ValueError(f"MISSING_EVIDENCE:{','.join(sorted(missing))}")
    receipt = {
        "schema_version": STAGE_B_SCHEMA_VERSION,
        "status": status,
        "backend_id": STAGE_B_BACKEND_ID,
        "run_id": run_id,
        "certified_stage_a_candidate_sha": certified_stage_a_candidate_sha,
        **{key: evidence[key] for key in REQUIRED_EVIDENCE},
    }
    return validate_stage_b_receipt(receipt)

