"""Task 19 — prove v1/v2 stay frozen and that a local PASS is not a certification.

Revision-9 plan, Task 19.

Three independent guarantees:

* the historical v1/v2 fixture bytes are unchanged (recorded digests);
* the v2 version-local evaluator still reproduces its own local ``PASS``;
* presenting that same local ``PASS`` at the v3 certification surface yields
  ``HISTORICAL_V2_NON_PROMOTING`` with exit 20 and rewrites nothing.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from gate0.feasibility.macos_stage_b_contract import compare_stage_b_v2_receipts  # noqa: F401
from gate0.feasibility.macos_stage_b_verdict import derive_stage_b_v2_verdict

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "verify-stage-b-sandbox.py"
V1 = REPO / "tests/gate0/fixtures/stage-b-v2/v1_receipt.json"
V2 = REPO / "tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json"
V2_RECEIPT_PATH = V2
NOW = "2026-09-13T22:30:00+00:00"
V1_FIXTURE_SHA = "2fcd375d08c2a823ef0f4c8e4667d23e33ed5757f755e713566169658e958147"
V2_FIXTURE_SHA = "3348124455a9ecc1361897813b74c9abe0109508b2e4c89c1abc82659e9e83dd"


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                          cwd=REPO, env={**os.environ, "PYTHONPATH": "src"})


def test_historical_fixtures_are_byte_preserved():
    assert _sha256(V1) == V1_FIXTURE_SHA
    assert _sha256(V2) == V2_FIXTURE_SHA


def test_v2_version_local_evaluator_still_reproduces_its_local_verdict(
        v2_pass_candidate, v2_evidence):
    result = derive_stage_b_v2_verdict(v2_pass_candidate(),
                                       os_evidence_captures=v2_evidence["captures"],
                                       target_safety_artifact=v2_evidence["artifact"],
                                       now=NOW)
    assert result["verdict"] == "PASS"


def test_local_pass_is_not_a_v3_certification():
    r = _cli("--certification-surface", "v3", str(V2))
    p = json.loads(r.stdout)
    assert p["status"] == "HISTORICAL_V2_NON_PROMOTING"
    assert p["promoting"] is False
    assert r.returncode == 20


def test_no_historical_receipt_is_rewritten():
    before = {str(p): _sha256(p) for p in (V1, V2)}
    for p in (V1, V2):
        _cli("--certification-surface", "v3", str(p))
    assert {str(p): _sha256(p) for p in (V1, V2)} == before
