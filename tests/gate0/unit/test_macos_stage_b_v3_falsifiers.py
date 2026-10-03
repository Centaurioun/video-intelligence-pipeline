"""Task 18 — the 25 governing falsifier sensitivity nodes (39 collected cases).

Revision-9 plan, Task 18, executed against the now-PASS-capable synthetic
verifier surface (owner amendment, §6).  This is a **cross-cutting sensitivity
audit**, not the primary TDD proof: each governing requirement's behavioural RED
occurred in Tasks 7-17.  Here every requirement must independently make an
otherwise-clean candidate FAIL in its own expected way.

Accounting (R4-4): **25 governing requirements**, **25 distinct function names**,
**39 collected cases** (25 base + 4 extra for f8 + 9 extra for f21 + 1 extra for
f14).  The collected count is the final authority.
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from gate0.feasibility.macos_stage_b_verdict import derive_stage_b_v3_verdict

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "verify-stage-b-sandbox.py"
V2 = REPO / "tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json"
ALL_FIVE_ROWS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped",
                 "hostname_resolver_shaped")
STAGE_A_OBSERVATION_KEYS = ("status", "model", "ffmpeg", "ffprobe", "image", "text",
                            "pts_oracle", "processor_digest", "preprocessing_digest",
                            "resources")


def _fail(receipt, evidence, code):
    out = derive_stage_b_v3_verdict(receipt, **evidence)
    assert out.get("promoting") is False, f"a falsifier reached PASS: {code}"
    assert out["verdict"] != "PASS"
    assert out["failure_code"] == code, (out["failure_code"], code)
    return out


def _cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                          cwd=REPO, env={**os.environ, "PYTHONPATH": "src"})


# 1
def test_f1_worker_schema_mismatch(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["worker_receipt"]["schema_version"] = "stage-b-worker.v2"
    _fail(r, full_v3_evidence, "INVALID_WORKER_SCHEMA_VERSION")


# 2
def test_f2_worker_run_id_mismatch(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["worker_receipt"]["run_id"] = "somebody-else"
    _fail(r, full_v3_evidence, "WORKER_RUN_ID_MISMATCH")


# 3
def test_f3_worker_not_succeeded(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["worker_receipt"]["status"] = "NEEDS_WORK"
    _fail(r, full_v3_evidence, "WORKER_RECEIPT_NOT_SUCCEEDED")


# 4
def test_f4_identity_maps_absent(make_v3_receipt, full_v3_evidence):
    """A MISSING identity map is an instant model_mutation contradiction.

    The terminal sweep runs first and independently (R5-6), and its pure
    ``prohibited_contradiction`` helper reads the identity pair: with
    ``model_mutation`` declared False, an absent/None map contradicts that
    declaration.  The terminal code is therefore the STRONGER security failure,
    not the structural ``WORKER_REQUIRED_FIELD_MISSING``.  The structural path
    remains covered by its own Task-7 node.
    """
    r = make_v3_receipt()
    r["worker_receipt"].pop("immutable_identity_before")
    out = _fail(r, full_v3_evidence, "PROHIBITED_ACTION_CONTRADICTS_OBSERVED")
    assert out["terminal_security_failure"] is True


# 5
def test_f5_identity_maps_drift(make_v3_receipt, full_v3_evidence):
    """Identity DRIFT is likewise a terminal model_mutation contradiction."""
    r = make_v3_receipt()
    r["worker_receipt"]["immutable_identity_after"] = {"python_executable": "b" * 64}
    out = _fail(r, full_v3_evidence, "PROHIBITED_ACTION_CONTRADICTS_OBSERVED")
    assert out["terminal_security_failure"] is True


# 6
def test_f6_source_digest_substitution(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    ident = r["worker_receipt"]["execution_source_identity_before"]
    ident["source_digest"] = "sha256:" + "0" * 64
    _fail(r, full_v3_evidence, "EXECUTION_SOURCE_IDENTITY_MISMATCH")


# 7
def test_f7_execution_mode_substitution(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["worker_receipt"]["execution_mode"] = "STAGE_A_AND_STAGE_B"
    _fail(r, full_v3_evidence, "STAGE_A_EXECUTION_STATE_INVALID")


# 8
@pytest.mark.parametrize("row", ALL_FIVE_ROWS)
def test_f8_five_row_divergence(row, make_v3_receipt, full_v3_evidence):
    """A NON-terminal field diverges outer vs worker, so the BINDING predicate
    (not the terminal sweep) is what catches it.  A byte/connection mutation
    would be caught by the sweep first, which is a different requirement."""
    r = make_v3_receipt()
    r["network"]["probes"][row]["attempted"] = False
    _fail(r, full_v3_evidence, f"NETWORK_ROW_BINDING_MISMATCH:{row}")


# 9
def test_f9_c4_lineage_mismatch(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["worker_receipt"]["child_inheritance"]["probe_parent_pid"] = 999
    _fail(r, full_v3_evidence, "C4_LINEAGE_MISMATCH")


# 10
def test_f10_c4_boundary_evidence_absent(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    evidence = dict(full_v3_evidence)
    pid = r["worker_receipt"]["child_inheritance"]["probe_child_pid"]
    evidence["os_evidence_captures"] = {
        k: v for k, v in full_v3_evidence["os_evidence_captures"].items() if k != pid}
    _fail(r, evidence, "C4_BOUNDARY_EVIDENCE_ABSENT")


# 11
def test_f11_lifecycle_exit_nonzero(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["lifecycle"]["exit_status"] = 1
    _fail(r, full_v3_evidence, "LIFECYCLE_EXIT_STATUS_NONZERO")


# 12
def test_f12_lifecycle_not_completed(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["lifecycle"]["termination_reason"] = "killed"
    _fail(r, full_v3_evidence, "LIFECYCLE_TERMINATION_NOT_COMPLETED")


# 13
def test_f13_lifecycle_surviving_child(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["lifecycle"]["post_cleanup_alive"] = True
    _fail(r, full_v3_evidence, "LIFECYCLE_ALIVE_AFTER_CLEANUP")


# 14
@pytest.mark.parametrize("mutate", [
    lambda r: r["lifecycle"].__setitem__("orphaned_child_pids", [4242]),
    lambda r: r["lifecycle"].pop("orphaned_child_pids"),
])
def test_f14_orphan_census(mutate, make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    mutate(r)
    _fail(r, full_v3_evidence, "ORPHAN_CHILD_EVIDENCE_NOT_OBSERVED")


# 15
def test_f15_filesystem_deny_not_denied(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["filesystem"]["operations"][0]["os_permission_denied"] = False
    _fail(r, full_v3_evidence, "FILESYSTEM_DENY_SUCCEEDED")


# 16
def test_f16_filesystem_raw_evidence_missing(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["filesystem"]["operations"][0].pop("raw_evidence_digest")
    _fail(r, full_v3_evidence, "FILESYSTEM_RAW_EVIDENCE_MISSING")


# 17
def test_f17_prohibited_action_true(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["prohibited_actions"]["provider_cloud"] = True
    _fail(r, full_v3_evidence, "PROHIBITED_ACTION_SECURITY_FAILURE")


# 18
def test_f18_prohibited_authorization_unavailable(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    evidence = dict(full_v3_evidence)
    evidence["authorization"] = None
    _fail(r, evidence, "PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED")


# 19
def test_f19_environment_producer_spoof(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["environment_sanitation_state"] = "SATISFIED"
    _fail(r, full_v3_evidence, "PRODUCER_ENVIRONMENT_SANITATION_STATE")


# 20
def test_f20_environment_allowlist_drift(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    env = r["worker_receipt"]["environment"]
    env["keys"], env["values"], env["key_count"] = ["EVIL"], {"EVIL": "1"}, 1
    env["scan_scope_keys"] = ["EVIL"]
    _fail(r, full_v3_evidence, "C5_C6_C7_ENVIRONMENT_NOT_SANITIZED:EVIL")


# 21
@pytest.mark.parametrize("key", STAGE_A_OBSERVATION_KEYS)
def test_f21_stage_a_fabricated(key, make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["worker_receipt"]["stage_a"][key] = {"any": 1}
    _fail(r, full_v3_evidence, f"STAGE_A_FABRICATED_OBSERVATION:{key}")


# 22
def test_f22_artifact_bound_to_v2_is_not_v3_valid(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    evidence = dict(full_v3_evidence)
    artifact = copy.deepcopy(full_v3_evidence["target_safety_artifact"])
    artifact["configuration_binding"]["receipt_schema_version"] = "stage-b-app-sandbox.v2"
    from gate0.feasibility.macos_stage_b_target_safety import artifact_digest
    artifact["artifact_digest"] = artifact_digest(artifact)
    evidence["target_safety_artifact"] = artifact
    _fail(r, evidence, "C15_NOT_VALIDATED")


# 23
def test_f23_stale_target_safety_artifact(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    evidence = dict(full_v3_evidence)
    evidence["now"] = "2026-09-20T12:00:00+00:00"      # outside the artifact window
    _fail(r, evidence, "C15_NOT_VALIDATED")


# 24
def test_f24_historical_receipts_are_never_promoted():
    r = _cli("--certification-surface", "v3", str(V2))
    payload = json.loads(r.stdout)
    assert payload["promoting"] is False
    assert payload["status"] == "HISTORICAL_V2_NON_PROMOTING"
    assert r.returncode == 20


# 25
def test_f25_v3_receipt_rejected_by_legacy_semantics(tmp_path):
    """A v3 envelope presented to the LEGACY surface is refused, never promoted."""
    envelope = {"schema_version": "stage-b-app-sandbox.v3", "run_id": "r1",
                "status": "SUCCEEDED", "worker_receipt": {}}
    path = tmp_path / "v3.json"
    path.write_text(json.dumps(envelope), encoding="utf-8")
    r = _cli(str(path))
    assert r.returncode == 20
    assert "INVALID_SCHEMA_VERSION" in r.stderr
