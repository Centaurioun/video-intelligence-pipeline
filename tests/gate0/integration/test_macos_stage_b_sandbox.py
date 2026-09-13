from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from gate0.feasibility.macos_stage_b_contract import CERTIFIED_STAGE_A_CANDIDATE_SHA, STAGE_B_SCHEMA_VERSION_V1 as STAGE_B_SCHEMA_VERSION


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "verify-stage-b-sandbox.py"

# R5: the prohibited-action scan must keep rejecting every prohibited action.
# The exact eight-key tuple and the exit-20 source pin live in
# tests/gate0/unit/test_stage_b_protected_symbols.py; this file proves the
# runtime rejection per key.
PROHIBITED_KEYS = (
    "protected_media",
    "provider_cloud",
    "mps_cuda",
    "issue17",
    "gate_promotion",
    "model_mutation",
    "network_extension",
    "system_filtering",
)


def receipt() -> dict:
    probes = {name: {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0} for name in ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped", "provider_shaped")}
    return {
        "schema_version": STAGE_B_SCHEMA_VERSION, "status": "SUCCEEDED", "backend_id": "macos_app_sandbox_v1", "run_id": "synthetic-1",
        "certified_stage_a_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA, "scope": "SYNTHETIC_ONLY",
        "bundle": {"app_sandbox": True}, "signing": {"signature_status": "VALID", "identity": "Apple Development: synthetic", "designated_requirement": "anchor apple generic"},
        "entitlements": {"app_sandbox": True, "network_client": False, "network_server": False, "inherit": False},
        "runtime_identity": {}, "model": {}, "ffmpeg": {}, "filesystem": {"allow": "PASS", "deny": {"boundary": "APP_SANDBOX", "outcome": "DENIED"}},
        "network": {"probes": probes},
        "child_inheritance": {"observed": True, "boundary": "APP_SANDBOX"},
        "lifecycle": {"no_orphaned_children": True, "exit_status": 0, "termination_reason": "completed", "post_cleanup_alive": False},
        "repeatability": {"app_digest": "a", "signature_identity": "Apple Development: synthetic", "entitlements_digest": "e"},
        "prohibited_actions": {"protected_media": False, "provider_cloud": False, "mps_cuda": False, "issue17": False, "gate_promotion": False, "model_mutation": False, "network_extension": False, "system_filtering": False},
    }


def run(path: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), str(path), *extra], cwd=ROOT, text=True, capture_output=True)


def test_synthetic_receipt_passes(tmp_path: Path):
    path = tmp_path / "receipt.json"; path.write_text(json.dumps(receipt()))
    result = run(path)
    assert result.returncode == 0, result.stderr


def test_missing_signature_fails_closed(tmp_path: Path):
    value = receipt(); value["signing"].pop("signature_status")
    path = tmp_path / "receipt.json"; path.write_text(json.dumps(value))
    result = run(path)
    assert result.returncode == 20 and "SIGNATURE_NOT_VALID" in result.stderr


def test_missing_os_denial_evidence_fails_closed(tmp_path: Path):
    value = receipt(); value["network"]["probes"]["remote_tcp"]["outcome"] = "TIMEOUT"
    path = tmp_path / "receipt.json"; path.write_text(json.dumps(value))
    result = run(path)
    assert result.returncode == 20 and "NOT_DENIED" in result.stderr


@pytest.mark.parametrize("field", ["boundary", "outcome"])
def test_missing_filesystem_denial_evidence_fails_closed(tmp_path: Path, field: str):
    value = receipt(); value["filesystem"]["deny"].pop(field)
    path = tmp_path / "receipt.json"; path.write_text(json.dumps(value))
    result = run(path)
    assert result.returncode == 20


# ---------------------------------------------------------------------------
# R5: the prohibited-action scan continues to reject prohibited actions.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("key", PROHIBITED_KEYS)
def test_r5_prohibited_action_true_is_rejected_with_exit_20(tmp_path: Path, key: str):
    value = receipt()
    value["prohibited_actions"][key] = True
    path = tmp_path / "receipt.json"; path.write_text(json.dumps(value))
    result = run(path)
    assert result.returncode == 20, result.stdout
    assert f"PROHIBITED_ACTION_NOT_CLOSED:{key}" in result.stderr


def test_r5_prohibited_tuple_is_unchanged(tmp_path: Path):
    """Every prohibited key is closed on the accepted receipt and independently required."""
    value = receipt()
    assert set(value["prohibited_actions"]) == set(PROHIBITED_KEYS)
    assert all(value["prohibited_actions"][key] is False for key in PROHIBITED_KEYS)
    # A silent removal of one key from the receipt must not read as closed.
    for key in PROHIBITED_KEYS:
        mutated = receipt()
        del mutated["prohibited_actions"][key]
        path = tmp_path / "receipt.json"; path.write_text(json.dumps(mutated))
        result = run(path)
        assert result.returncode == 20, key

