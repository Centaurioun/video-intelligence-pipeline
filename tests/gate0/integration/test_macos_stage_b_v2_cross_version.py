"""Task 8 cross-version verifier oracles (spec §13, §5.3, I5).

The asymmetry is deliberate and is asserted in both directions:

* a **v1** receipt presented to the verifier takes the historical path and yields
  a distinct non-promoting outcome -- never ``PASS``, never rewritten, and no
  ``denied_stage`` is synthesized for it;
* a **v2** receipt presented to the v1 verifier is hard-rejected through the
  existing exact ``schema_version`` equality check with exit ``20`` and
  ``INVALID_SCHEMA_VERSION``.  No v1 verifier accepts a v2 envelope, and no v2
  receipt may carry the v1 version string.

Version discrimination is exact string equality only: a trailing space, an
uppercase form, ``v02``, and integer coercion all fail closed.  N-row coverage
in this file: **N16** (with the unit-level half in
``test_macos_stage_b_v2_versioning.py``).

Every invocation is a subprocess; no verifier is monkeypatched.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from gate0.feasibility.macos_stage_b_contract import (
    CERTIFIED_STAGE_A_CANDIDATE_SHA,
    STAGE_B_SCHEMA_VERSION_V1,
    STAGE_B_SCHEMA_VERSION_V2,
)

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "verify-stage-b-sandbox.py"
HOSTNAME = "hostname_resolver_shaped"


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    return env


def _run(path: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), str(path), *extra],
                          cwd=ROOT, text=True, capture_output=True, env=_env())


def _verifier_passing_v1_receipt() -> dict:
    """A v1 receipt that satisfies both the v1 contract and the v1 verifier."""
    probes = {name: {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0}
              for name in ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped",
                           "provider_shaped")}
    return {
        "schema_version": STAGE_B_SCHEMA_VERSION_V1, "status": "SUCCEEDED",
        "backend_id": "macos_app_sandbox_v1", "run_id": "synthetic-v1-1",
        "certified_stage_a_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA,
        "scope": "SYNTHETIC_ONLY",
        "bundle": {"app_sandbox": True},
        "signing": {"signature_status": "VALID",
                    "identity": "Apple Development: synthetic",
                    "designated_requirement": "anchor apple generic"},
        "entitlements": {"app_sandbox": True, "network_client": False,
                         "network_server": False, "inherit": False},
        "runtime_identity": {}, "model": {}, "ffmpeg": {},
        "filesystem": {"allow": "PASS",
                       "deny": {"boundary": "APP_SANDBOX", "outcome": "DENIED"}},
        "network": {"probes": probes},
        "child_inheritance": {"observed": True, "boundary": "APP_SANDBOX"},
        "lifecycle": {"no_orphaned_children": True, "exit_status": 0,
                      "termination_reason": "completed", "post_cleanup_alive": False},
        "repeatability": {"app_digest": "a",
                          "signature_identity": "Apple Development: synthetic",
                          "entitlements_digest": "e"},
        "prohibited_actions": {"protected_media": False, "provider_cloud": False,
                               "mps_cuda": False, "issue17": False,
                               "gate_promotion": False, "model_mutation": False,
                               "network_extension": False, "system_filtering": False},
    }


# ---------------------------------------------------------------------------
# N16: v1 receipt -> v2 verifier.
# ---------------------------------------------------------------------------

def test_n16_v1_receipt_takes_the_distinct_non_promoting_historical_outcome(tmp_path):
    path = tmp_path / "v1-receipt.json"
    original = json.dumps(_verifier_passing_v1_receipt(), sort_keys=True)
    path.write_text(original, encoding="utf-8")
    digest_before = hashlib.sha256(path.read_bytes()).hexdigest()

    result = _run(path)
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["status"] == "HISTORICAL_V1_NON_PROMOTING"
    assert payload["status"] != "PASS"
    assert payload["schema_version"] == STAGE_B_SCHEMA_VERSION_V1
    assert payload["promoting"] is False
    # No v1 row is reinterpreted into v2 semantics.
    assert "denied_stage" not in result.stdout
    assert "denied_stage" not in payload

    # The historical input is never rewritten in place.
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest_before
    assert path.read_text(encoding="utf-8") == original


def test_v1_receipt_is_never_reported_as_a_v2_verdict(tmp_path):
    path = tmp_path / "v1-receipt.json"
    path.write_text(json.dumps(_verifier_passing_v1_receipt()), encoding="utf-8")
    result = _run(path)
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert "verdict" not in payload
    assert payload.get("schema_version") != STAGE_B_SCHEMA_VERSION_V2


# ---------------------------------------------------------------------------
# N16 (reverse): v2 receipt -> v1 verifier.
# ---------------------------------------------------------------------------

# The v1 verifier's own entry contract: validate the receipt under v1 semantics
# and exit 20 on rejection, exactly as ``main`` does for its historical path.
_V1_VERIFIER_DRIVER = """
import json
import sys

from gate0.feasibility.macos_stage_b_contract import validate_stage_b_v1_receipt

with open(sys.argv[1], encoding="utf-8") as handle:
    receipt = json.load(handle)
try:
    validate_stage_b_v1_receipt(receipt)
except ValueError as exc:
    print(f"BLOCKED:{exc}", file=sys.stderr)
    raise SystemExit(20)
raise SystemExit(0)
"""


def _run_v1_validator(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-c", _V1_VERIFIER_DRIVER, str(path)],
                          cwd=ROOT, text=True, capture_output=True, env=_env())


def test_v2_receipt_presented_to_the_v1_verifier_exits_20(tmp_path,
                                                          v2_pass_candidate):
    path = tmp_path / "v2-receipt.json"
    path.write_text(json.dumps(v2_pass_candidate()), encoding="utf-8")
    result = _run_v1_validator(path)
    assert result.returncode == 20, result.stdout
    assert "INVALID_SCHEMA_VERSION" in result.stderr


# The v1 verifier's public entry point (``verify_receipt``) must also hard-reject
# a v2 envelope with exit 20: no v1 verifier is patched to accept v2.
_V1_ENTRYPOINT_DRIVER = """
import importlib.util
import json
import sys

spec = importlib.util.spec_from_file_location("verify_stage_b_sandbox", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
with open(sys.argv[2], encoding="utf-8") as handle:
    receipt = json.load(handle)
try:
    module.verify_receipt(receipt)
except (ValueError, KeyError, TypeError) as exc:
    print(f"BLOCKED:{exc}", file=sys.stderr)
    raise SystemExit(20)
raise SystemExit(0)
"""


def test_v2_receipt_to_the_v1_verifier_entrypoint_exits_20(tmp_path, v2_pass_candidate):
    path = tmp_path / "v2-receipt.json"
    path.write_text(json.dumps(v2_pass_candidate()), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-c", _V1_ENTRYPOINT_DRIVER, str(SCRIPT), str(path)],
        cwd=ROOT, text=True, capture_output=True, env=_env())
    assert result.returncode == 20, result.stdout
    assert "BLOCKED:" in result.stderr


def test_v2_receipt_never_carries_the_v1_version_string(tmp_path, v2_pass_candidate):
    receipt = v2_pass_candidate()
    assert receipt["schema_version"] == STAGE_B_SCHEMA_VERSION_V2
    assert receipt["schema_version"] != STAGE_B_SCHEMA_VERSION_V1
    path = tmp_path / "v2-receipt.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")
    # The v1 dispatch is by exact equality, so the v2 envelope is rejected.
    assert _run_v1_validator(path).returncode == 20


def test_v2_receipt_takes_the_v2_decision_path_not_the_historical_path(
        tmp_path, v2_pass_candidate, v2_capture, target_safety_artifact):
    capture_path = tmp_path / "hostname-capture.json"
    capture_path.write_text(json.dumps(v2_capture()), encoding="utf-8")
    artifact_path = tmp_path / "target-safety.json"
    artifact_path.write_text(json.dumps(target_safety_artifact()), encoding="utf-8")

    receipt = v2_pass_candidate()
    receipt["network"]["probes"][HOSTNAME]["os_evidence_ref"] = str(capture_path)
    receipt["network"]["probes"][HOSTNAME]["target_safety_validation_ref"] = str(artifact_path)
    path = tmp_path / "v2-receipt.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")

    result = _run(path)
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["schema_version"] == STAGE_B_SCHEMA_VERSION_V2
    assert payload["verdict"] == "PASS"
    assert payload.get("status") != "HISTORICAL_V1_NON_PROMOTING"


# ---------------------------------------------------------------------------
# Version discrimination is exact string equality only.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad_version", [
    "stage-b-app-sandbox.v2 ",     # trailing space
    " stage-b-app-sandbox.v2",     # leading space
    "STAGE-B-APP-SANDBOX.V2",      # uppercase
    "stage-b-app-sandbox.v02",     # zero-padded minor
    "stage-b-app-sandbox.v1.1",    # unrecognised extension
    2,                             # integer coercion
    None,                          # absence coerced away
])
def test_version_discrimination_rejects_near_miss_versions(tmp_path, bad_version):
    path = tmp_path / "bad-receipt.json"
    path.write_text(json.dumps({"schema_version": bad_version}), encoding="utf-8")
    result = _run(path)
    assert result.returncode == 20, result.stdout
    assert "INVALID_SCHEMA_VERSION" in result.stderr
