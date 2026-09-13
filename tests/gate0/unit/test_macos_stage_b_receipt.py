import pytest

from gate0.feasibility.macos_stage_b_receipt import assemble_stage_b_receipt
from gate0.feasibility.macos_stage_b_contract import CERTIFIED_STAGE_A_CANDIDATE_SHA


def evidence():
    probes = {name: {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0}
              for name in ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped", "provider_shaped")}
    worker = {"stage_a": {"runtime_identity": {}, "model": {}, "ffmpeg": {}},
              "filesystem": {"allow": {}, "deny": {}}, "network": {"probes": probes},
              "child_inheritance": {"observed": True}}
    return {"worker_receipt": worker,
            "runner_attestation": {"lifecycle": {"no_orphaned_children": True}},
            "signing": {"signature_status": "VALID", "identity": "dev", "designated_requirement": "anchor apple generic"},
            "bundle": {"app_sandbox": True},
            "entitlements": {"app_sandbox": True, "network_client": False, "network_server": False, "inherit": False},
            "repeatability": {}, "prohibited_actions": {}}


def test_assembles_explicit_evidence():
    receipt = assemble_stage_b_receipt(run_id="run-1", **evidence())
    assert receipt["certified_stage_a_candidate_sha"] == CERTIFIED_STAGE_A_CANDIDATE_SHA


def test_missing_section_is_not_security_default():
    value = evidence(); value["worker_receipt"].pop("network")
    with pytest.raises(ValueError, match="NETWORK_EVIDENCE_MISSING"):
        assemble_stage_b_receipt(run_id="run-1", **value)


def test_missing_transmitted_bytes_is_not_zero():
    value = evidence(); value["worker_receipt"]["network"]["probes"]["remote_tcp"].pop("transmitted_bytes")
    with pytest.raises(ValueError, match="TRANSMITTED_BYTES_NOT_OBSERVED"):
        assemble_stage_b_receipt(run_id="run-1", **value)


def test_v1_assembly_still_emits_v1_after_the_version_fence():
    """No v2-labelled v1 envelope can be produced at this revision."""
    from gate0.feasibility.macos_stage_b_contract import STAGE_B_SCHEMA_VERSION_V1

    receipt = assemble_stage_b_receipt(run_id="run-1", **evidence())
    assert receipt["schema_version"] == STAGE_B_SCHEMA_VERSION_V1


def test_v1_assembly_never_emits_a_v2_version_string():
    from gate0.feasibility.macos_stage_b_contract import STAGE_B_SCHEMA_VERSION_V2

    receipt = assemble_stage_b_receipt(run_id="run-1", **evidence())
    assert receipt["schema_version"] != STAGE_B_SCHEMA_VERSION_V2
