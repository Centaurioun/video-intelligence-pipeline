"""Task 16 — v3 assembler, v3 target-safety binding and the run-evidence package.

Revision-9 plan, Task 16.

Three separate guarantees:

* the v3 assembler builds the OUTER ``lifecycle`` **exclusively** from the runner
  attestation — it never synthesizes ``no_orphaned_children`` and never writes a
  worker-level ``lifecycle``;
* the target-safety artifact binds the v3 envelope AND the run-evidence
  identities, including the execution-source digest;
* the run-evidence package records every required binding, and stamps
  ``lifecycle_runtime_feasibility = "NOT_OBSERVED"`` pre-live.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_receipt import assemble_stage_b_v3_receipt
from gate0.feasibility.macos_stage_b_target_safety import generate_target_safety_artifact
from gate0.feasibility.macos_stage_b_v3_schema import CENSUS_METHOD

REPO = Path(__file__).resolve().parents[3]
SYNTHETIC_LITERAL = "stage-b-synthetic-resolver-probe.invalid"
APPROVED_CN = "Apple Development: yiseri@gmail.com (67CW4SFWPM)"
DR_FORM = ('identifier "org.centaurioun.video-intelligence-pipeline.gate0.stageb" '
           'and anchor apple generic and certificate leaf[subject.CN]')
BASELINE_ENTITLEMENT_SHA = "c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4"
SIGNING = {"signature_status": "VALID", "identity": APPROVED_CN, "designated_requirement": DR_FORM}
BUNDLE = {"app_sandbox": True}
ENTITLEMENTS = {"app_sandbox": True, "network_client": False, "network_server": False,
                "inherit": False, "inventory_complete": True, "temporary_exceptions": []}
REPEATABILITY = {"app_digest": "a" * 64, "signature_identity": APPROVED_CN,
                 "entitlements_digest": BASELINE_ENTITLEMENT_SHA}


def _load_controller():
    """The signed controller is a hyphenated script, so load it by path."""
    path = REPO / "scripts" / "stage-b-signed-controller.py"
    spec = importlib.util.spec_from_file_location("stage_b_signed_controller", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def controller():
    return _load_controller()


def test_assembler_builds_outer_lifecycle_without_synthesis(v3_worker_receipt, runner_attestation):
    r = assemble_stage_b_v3_receipt(worker_receipt=v3_worker_receipt,
                                    runner_attestation=runner_attestation, signing=SIGNING,
                                    bundle=BUNDLE, entitlements=ENTITLEMENTS, run_id="r1",
                                    execution_mode="STAGE_B_NETWORK_EVIDENCE_ONLY",
                                    repeatability=REPEATABILITY)
    assert "lifecycle" not in r["worker_receipt"]
    assert r["lifecycle"]["orphaned_child_pids"] == []
    assert r["lifecycle"]["census_method"] == CENSUS_METHOD
    assert "no_orphaned_children" not in r["lifecycle"]
    assert r["schema_version"] == "stage-b-app-sandbox.v3"
    assert r["execution_mode"] == "STAGE_B_NETWORK_EVIDENCE_ONLY"


def test_target_safety_artifact_binds_v3_and_run_evidence(v3_run_config, tmp_path):
    out = tmp_path / "artifact.json"
    generate_target_safety_artifact(literal=SYNTHETIC_LITERAL, run_config=v3_run_config,
                                    output=out)
    b = json.loads(out.read_text())["configuration_binding"]
    assert b["receipt_schema_version"] == "stage-b-app-sandbox.v3"
    assert b["execution_mode"] == "STAGE_B_NETWORK_EVIDENCE_ONLY"
    # The artifact module's digest predicate requires a BARE 64-hex sha256, so the
    # generator normalizes the source identity's "sha256:"-prefixed digest at the
    # boundary rather than loosening the artifact's own digest rule.
    assert b["execution_source_identity_digest"] == "c" * 64


def test_run_evidence_package_records_every_required_binding(tmp_path, v3_run_config, controller):
    artifact = tmp_path / "artifact.json"
    generate_target_safety_artifact(literal=SYNTHETIC_LITERAL, run_config=v3_run_config,
                                    output=artifact)
    controller.write_run_evidence(tmp_path, run_id="r1", run_config=v3_run_config,
                                  app_digest="a" * 64,
                                  entitlement_digest=BASELINE_ENTITLEMENT_SHA,
                                  source_identity_digest="sha256:" + "s" * 64,
                                  target_safety_artifact=artifact)
    pkg = json.loads((tmp_path / "r1" / "run-evidence.json").read_text())
    for key in ("run_id", "execution_mode", "target_literal", "receipt_schema_version",
                "worker_schema_version", "ruleset_version", "entitlement_inventory_digest",
                "run_config_digest", "app_digest", "execution_source_identity_digest",
                "historical_stage_a_candidate_sha", "target_safety_artifact",
                "lifecycle_runtime_feasibility"):
        assert key in pkg, key
    # Pre-live: real App-Sandbox lifecycle/census feasibility is NOT_OBSERVED.
    assert pkg["lifecycle_runtime_feasibility"] == "NOT_OBSERVED"
