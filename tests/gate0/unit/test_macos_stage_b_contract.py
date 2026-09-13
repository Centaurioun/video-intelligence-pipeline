import pytest

from gate0.feasibility.macos_stage_b_contract import (
    CERTIFIED_STAGE_A_CANDIDATE_SHA,
    STAGE_B_SCHEMA_VERSION_V1 as STAGE_B_SCHEMA_VERSION,
    compare_stage_b_receipts,
    validate_stage_b_receipt,
)


def _receipt():
    probes = {k: {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0} for k in ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped", "provider_shaped")}
    return {"schema_version": STAGE_B_SCHEMA_VERSION, "status": "SUCCEEDED", "backend_id": "macos_app_sandbox_v1", "run_id": "run-1", "certified_stage_a_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA, "bundle": {}, "signing": {}, "entitlements": {"app_sandbox": True, "network_client": False, "network_server": False, "inherit": False}, "runtime_identity": {}, "model": {}, "ffmpeg": {}, "filesystem": {"allow": "PASS", "deny": "PASS"}, "network": {"probes": probes}, "child_inheritance": {}, "lifecycle": {}, "repeatability": {}, "prohibited_actions": {}}


def test_validates_required_contract():
    assert validate_stage_b_receipt(_receipt())["backend_id"] == "macos_app_sandbox_v1"


@pytest.mark.parametrize("field", ["network", "filesystem", "entitlements", "model"])
def test_missing_required_field_fails_closed(field):
    receipt = _receipt(); receipt.pop(field)
    with pytest.raises(ValueError):
        validate_stage_b_receipt(receipt)


def test_network_timeout_is_not_sandbox_denial():
    receipt = _receipt(); receipt["network"]["probes"]["remote_tcp"]["outcome"] = "TIMEOUT"
    with pytest.raises(ValueError, match="NOT_DENIED"):
        validate_stage_b_receipt(receipt)


def test_transmitted_payload_is_rejected():
    receipt = _receipt(); receipt["network"]["probes"]["dns_udp"]["transmitted_bytes"] = 1
    with pytest.raises(ValueError, match="TRANSMITTED_BYTES"):
        validate_stage_b_receipt(receipt)


def test_repeat_comparison_ignores_only_run_variants():
    a = _receipt(); b = _receipt(); b["run_id"] = "run-2"; b["lifecycle"]["wall_seconds"] = 2
    assert compare_stage_b_receipts(a, b) == (False, "run_id")
