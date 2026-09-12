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
        for key, value in node.items(): _assert_closed(value, f"{path}.{key}")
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
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify-gate0.py"), "--schemas", "--foreign-keys", "--artifact-count=13"], cwd=ROOT, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr + result.stdout
    assert "artifact_count=13" in result.stdout
