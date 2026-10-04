"""Task 6 — the current-certification dispatcher and historical wrappers.

Revision-9 plan, Task 6 Step 1.

Version-local evaluation stays frozen and historical; **current certification
eligibility** is a separate layer admitting only a v3 envelope.  A v1 or v2
receipt presented at the v3 surface is evaluated version-locally for
traceability but is reported `NON_PROMOTING` and exits 20: a legacy exit status
never confers certification.  An unrecognised version is `INVALID_VERSION`.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "verify-stage-b-sandbox.py"
V1 = REPO / "tests/gate0/fixtures/stage-b-v2/v1_receipt.json"
V2 = REPO / "tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json"


def _cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                          cwd=REPO, env={**os.environ, "PYTHONPATH": "src"})


def test_v2_receipt_at_the_v3_surface_is_historical_non_promoting():
    r = _cli("--certification-surface", "v3", str(V2))
    p = json.loads(r.stdout)
    assert p["status"] == "HISTORICAL_V2_NON_PROMOTING"
    assert p["promoting"] is False
    assert p["historical_version_local_verdict"] in {"PASS", "NEEDS_WORK"}
    assert r.returncode == 20


def test_v1_receipt_at_the_v3_surface_is_historical_non_promoting():
    r = _cli("--certification-surface", "v3", str(V1))
    assert json.loads(r.stdout)["status"] == "HISTORICAL_V1_NON_PROMOTING"
    assert r.returncode == 20


def test_legacy_exit_status_does_not_confer_certification():
    assert _cli(str(V2)).returncode in (0, 20)
    assert json.loads(_cli("--certification-surface", "v3", str(V2)).stdout)["promoting"] is False


def test_unknown_version_is_invalid_at_the_v3_surface(tmp_path):
    p = tmp_path / "r.json"
    p.write_text(json.dumps({"schema_version": "stage-b-app-sandbox.v9"}))
    r = _cli("--certification-surface", "v3", str(p))
    assert r.returncode == 20 and "INVALID_VERSION" in r.stderr
