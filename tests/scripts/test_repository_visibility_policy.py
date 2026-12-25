"""Synthetic checks for the versioned repository visibility policy."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "scripts" / "verify-repository-visibility.py"
POLICY = ROOT / "docs" / "decisions" / "repository-publication-policy.json"
URL = "https://github.com/Centaurioun/video-intelligence-pipeline"
VISIBILITY_CASES = (
    ("PUBLIC", "PUBLIC", False, True),
    ("PUBLIC", "PRIVATE", True, False),
    ("PRIVATE", "PRIVATE", True, True),
    ("PRIVATE", "PUBLIC", False, False),
    ("PUBLIC", "PUBLIC", True, False),
    ("PUBLIC", "PUBLIC", 0, False),
    ("PUBLIC", "INTERNAL", False, False),
)


@pytest.mark.parametrize(("expected", "observed", "private", "accepted"), VISIBILITY_CASES)
def test_visibility_matches_only_consistent_policy(tmp_path, expected, observed, private, accepted):
    policy = json.loads(POLICY.read_text())
    policy["expected_visibility"] = expected
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(policy))
    metadata = {"url": URL, "visibility": observed, "isPrivate": private}
    result = subprocess.run([sys.executable, str(CHECK), str(path)], input=json.dumps(metadata),
                            text=True, capture_output=True)
    assert (result.returncode == 0) is accepted
    assert result.stdout.strip() == (expected if accepted else "")


@pytest.mark.parametrize("metadata", ["", "{", "null", "[]", '{"visibility":"PUBLIC"}',
                                      '{"url":"https://github.com/other/repo","visibility":"PUBLIC","isPrivate":false}'])
def test_missing_invalid_or_wrong_repository_metadata_fails(metadata):
    result = subprocess.run([sys.executable, str(CHECK), str(POLICY)], input=metadata,
                            text=True, capture_output=True)
    assert result.returncode != 0
    assert result.stdout == ""


def test_missing_or_invalid_policy_fails(tmp_path):
    metadata = json.dumps({"url": URL, "visibility": "PUBLIC", "isPrivate": False})
    path = tmp_path / "policy.json"
    for contents in (None, "{", "{}", '{"schema_version":true}'):
        if contents is not None:
            path.write_text(contents)
        result = subprocess.run([sys.executable, str(CHECK), str(path)], input=metadata,
                                text=True, capture_output=True)
        assert result.returncode != 0


def test_duplicate_metadata_and_policy_keys_fail_closed(tmp_path):
    metadata = '{"url":"' + URL + '","visibility":"PRIVATE","visibility":"PUBLIC","isPrivate":false}'
    result = subprocess.run([sys.executable, str(CHECK), str(POLICY)], input=metadata,
                            text=True, capture_output=True)
    assert result.returncode != 0

    policy = tmp_path / "policy.json"
    policy.write_text('{"schema_version":1,"repository":"Centaurioun/video-intelligence-pipeline",'
                      '"expected_visibility":"PRIVATE","expected_visibility":"PUBLIC","decision":"ADR-0005"}')
    result = subprocess.run([sys.executable, str(CHECK), str(policy)],
                            input=json.dumps({"url": URL, "visibility": "PUBLIC", "isPrivate": False}),
                            text=True, capture_output=True)
    assert result.returncode != 0

@pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity"])
@pytest.mark.parametrize("source", ["policy", "metadata"])
def test_nonfinite_json_values_fail_closed(tmp_path, constant, source):
    policy = POLICY.read_text()
    metadata = json.dumps({"url": URL, "visibility": "PUBLIC", "isPrivate": False})
    if source == "policy":
        policy = policy.rstrip()[:-1] + ', "extra": ' + constant + '}'
    else:
        metadata = metadata[:-1] + ', "extra": ' + constant + '}'
    path = tmp_path / "policy.json"
    path.write_text(policy)
    result = subprocess.run([sys.executable, str(CHECK), str(path)], input=metadata,
                            text=True, capture_output=True)
    assert result.returncode != 0
    assert result.stdout == ""
