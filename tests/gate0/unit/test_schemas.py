"""Golden structural and cross-artifact contract tests for all 13 T01 owners."""
import json
import subprocess
import sys
from pathlib import Path
import pytest
from gate0.contracts.validator import ARTIFACT_FILENAMES, ContractError, validate_artifact_set
ROOT = Path(__file__).resolve().parents[3]
SCHEMA_ROOT = ROOT / "schemas" / "gate0"

def test_registry_is_exactly_the_closed_thirteen_artifact_set():
    registry = json.loads((SCHEMA_ROOT / "registry.json").read_text())
    assert tuple(registry["artifacts"]) == ARTIFACT_FILENAMES and len(ARTIFACT_FILENAMES) == 13
    assert set(registry["schemas"]) == set(ARTIFACT_FILENAMES)
    for name in ARTIFACT_FILENAMES:
        assert (SCHEMA_ROOT / registry["schemas"][name]).is_file()

def _assert_closed(node, path="schema"):
    if isinstance(node, dict):
        if node.get("type") == "object" or "properties" in node:
            assert node.get("additionalProperties") is False, path
        for key, value in node.items():
            # ``if``/``then``/``else`` hold partial applicator conditions (e.g.
            # record_type -> payload branch binding), not closed object shapes;
            # their property maps intentionally omit additionalProperties.
            if key in {"if", "then", "else"}:
                continue
            _assert_closed(value, f"{path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node): _assert_closed(value, f"{path}[{index}]")

@pytest.mark.parametrize("artifact", ARTIFACT_FILENAMES)
def test_every_artifact_schema_is_closed_and_has_required_fields(artifact):
    registry = json.loads((SCHEMA_ROOT / "registry.json").read_text())
    schema_path = SCHEMA_ROOT / registry["schemas"][artifact]
    if artifact == "gate_decision.md":
        raw = schema_path.read_bytes()
        assert raw and b"\r" not in raw
        text = raw.decode("utf-8")
        assert text == text.rstrip() + "\n"
        assert text.strip()
        return
    schema = json.loads(schema_path.read_text())
    assert schema.get("properties") and schema.get("required")
    _assert_closed(schema, artifact)

def test_artifact_count_rejects_missing_and_fourteenth_result():
    with pytest.raises(ContractError, match="exactly 13"):
        validate_artifact_set(ARTIFACT_FILENAMES[:-1], {})
    with pytest.raises(ContractError, match="exactly 13"):
        validate_artifact_set(ARTIFACT_FILENAMES + ("unexpected.json",), {})

def test_executable_verifier_wires_schema_and_count_checks():
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify-gate0.py"), "--schemas", "--artifact-count=13"], cwd=ROOT, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr + result.stdout
    assert "artifact_count=13" in result.stdout

def test_run_manifest_schema_resolves_sandbox_and_requires_residual_state_surface():
    schema = json.loads((SCHEMA_ROOT / "run_manifest.json").read_text())
    expected = {
        "schema_version", "run_id", "gate_owner_id", "source_revision_ids",
        "config_digest", "dependency_lock_digest", "policy_decision_ids",
        "thresholds", "runtime", "sandbox", "invocations", "blinding",
        "stage_transitions", "attempts", "artifact_envelopes",
        "representations", "repeat_comparisons", "status",
    }
    assert set(schema["required"]) == expected
    assert schema["properties"]["sandbox"] == {"$ref": "#/$defs/sandbox"}
    sandbox = schema["$defs"]["sandbox"]
    assert sandbox["type"] == "object"
    assert sandbox["additionalProperties"] is False
    assert set(sandbox["required"]) == {
        "bwrap_path", "bwrap_version", "bwrap_digest", "interpreter_path",
        "interpreter_version", "interpreter_digest", "read_only_mounts",
        "writable_mounts", "clearenv", "net_unshared", "argv_digest",
        "mount_policy_digest", "child_network_sentinel",
    }

def test_run_and_stage_status_namespaces_are_distinct():
    schema = json.loads((SCHEMA_ROOT / "run_manifest.json").read_text())
    assert "REPORTED" not in schema["$defs"]["stage_status"]["enum"]
    assert "REPORTED" in schema["$defs"]["run_status"]["enum"]
    assert schema["properties"]["status"] == {"$ref": "#/$defs/run_status"}
    assert schema["$defs"]["attempt"]["properties"]["stage_status"] == {"$ref": "#/$defs/stage_status"}
    assert schema["$defs"]["transition"]["properties"]["from_status"] == {"$ref": "#/$defs/stage_status"}
    assert schema["$defs"]["transition"]["properties"]["to_status"] == {"$ref": "#/$defs/stage_status"}

def test_runtime_ledger_egress_blocked_schema_carries_zero_byte_sentinel_evidence():
    schema = json.loads((SCHEMA_ROOT / "runtime_and_failure_ledger.json").read_text())
    event = schema["$defs"]["event"]
    assert {"policy_decision_id", "tool_identity", "destination", "protocol",
            "attempted_bytes", "transmitted_bytes", "payload"} <= set(event["properties"])
    assert event["properties"]["protocol"]["enum"] == ["DNS", "HTTP_PROXY", "PROVIDER", "LOOPBACK"]
    conditional = next(item for item in event["allOf"] if "if" in item)
    assert conditional["if"]["properties"]["event_type"]["const"] == "EGRESS_BLOCKED"
    required = set(conditional["then"]["required"])
    assert {"policy_decision_id", "tool_identity", "destination", "protocol",
            "attempted_bytes", "transmitted_bytes", "payload"} <= required
    assert conditional["then"]["properties"]["transmitted_bytes"] == {"const": 0}
    assert conditional["then"]["properties"]["payload"] == {"type": "null"}

def test_runtime_ledger_membership_is_artifact_id_set():
    schema = json.loads((SCHEMA_ROOT / "runtime_and_failure_ledger.json").read_text())
    assert schema["$defs"]["event"]["properties"]["affected_refs"]["items"] == {"$ref": "#/$defs/id"}
